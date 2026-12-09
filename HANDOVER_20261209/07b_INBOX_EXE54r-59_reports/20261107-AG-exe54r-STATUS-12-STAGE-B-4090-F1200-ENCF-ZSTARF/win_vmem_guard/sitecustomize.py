"""Windows virtual-memory commit guard for RTX 4090 Stage B (zstarF.pt / H1 eval).
Does not modify any existing repository file.
1. Defaults torch.load(..., mmap=True) when map_location is CPU on zip-format .pt files
   so 786 MB encF.pt and 1.7 GB m1_final_frozen.pt do not consume Windows pagefile commit.
2. Streams all model.safetensors weights (language_model + vision_tower + audio_tower + multi_modal_projector)
   in 64 MiB chunks directly to CUDA when Gemma4ForConditionalGeneration.from_pretrained is called on Windows,
   avoiding the 15 GiB pagefile commit spike of caching_allocator_warmup + safe_open when FreeVirtualMemory < 15 GiB.
"""
from __future__ import annotations

import json
import os
import struct
from pathlib import Path
from typing import Any

import torch

_ORIG_TORCH_LOAD = torch.load


def _mmap_torch_load(f: Any, *args: Any, **kwargs: Any) -> Any:
    map_loc = kwargs.get("map_location", None)
    if (
        "mmap" not in kwargs
        and (map_loc == "cpu" or map_loc == torch.device("cpu"))
        and isinstance(f, (str, os.PathLike))
    ):
        try:
            return _ORIG_TORCH_LOAD(f, *args, mmap=True, **kwargs)
        except Exception:
            pass
    return _ORIG_TORCH_LOAD(f, *args, **kwargs)


torch.load = _mmap_torch_load


def _stream_full_gemma4_win_cuda(
    model_id: str,
    torch_dtype: torch.dtype,
    device_map: str,
    token: str | None = None,
) -> Any:
    from transformers import AutoConfig, Gemma4ForConditionalGeneration

    st_path = Path(model_id) / "model.safetensors"
    with open(st_path, "rb") as fh:
        header_len = struct.unpack("<Q", fh.read(8))[0]
        header = json.loads(fh.read(header_len).decode("utf-8"))
        data_base = 8 + header_len

        cfg = AutoConfig.from_pretrained(model_id, token=token, trust_remote_code=True)
        with torch.device("meta"):
            model = Gemma4ForConditionalGeneration(cfg)

        lm = model.model.language_model
        lm.rotary_emb = type(lm.rotary_emb)(cfg.text_config, device=device_map)
        lm.embed_tokens._buffers["embed_scale"] = torch.tensor(
            cfg.text_config.hidden_size ** 0.5, dtype=torch_dtype, device=device_map
        )
        if hasattr(lm, "embed_tokens_per_layer"):
            lm.embed_tokens_per_layer._buffers["embed_scale"] = torch.tensor(
                cfg.text_config.hidden_size_per_layer_input ** 0.5,
                dtype=torch_dtype,
                device=device_map,
            )

        with torch.device(device_map):
            if hasattr(model.model, "vision_tower") and hasattr(model.model.vision_tower, "encoder"):
                vt_enc = model.model.vision_tower.encoder
                if hasattr(vt_enc, "rotary_emb"):
                    vt_enc.rotary_emb = type(vt_enc.rotary_emb)(cfg.vision_config)

            if hasattr(model.model, "audio_tower"):
                at = model.model.audio_tower
                if hasattr(at, "rel_pos_enc"):
                    at.rel_pos_enc = type(at.rel_pos_enc)(cfg.audio_config)
                if hasattr(at, "layers"):
                    for layer in at.layers:
                        if hasattr(layer, "self_attn") and "softcap" in getattr(layer.self_attn, "_buffers", {}):
                            sc_val = getattr(cfg.audio_config, "attn_logit_softcapping", 50.0) or 50.0
                            layer.self_attn._buffers["softcap"] = torch.tensor(
                                float(sc_val), dtype=torch_dtype, device=device_map
                            )

        valid_keys = {k for k, _ in model.named_parameters()} | {k for k, _ in model.named_buffers()}
        load_keys = [
            k for k in header.keys()
            if k != "__metadata__" and k in valid_keys
        ]
        load_keys.sort(key=lambda k: header[k]["data_offsets"][0])

        dtype_map = {
            "BF16": torch.bfloat16,
            "F16": torch.float16,
            "F32": torch.float32,
            "I64": torch.int64,
            "I32": torch.int32,
        }
        chunk_bytes = 64 << 20
        buf = bytearray(chunk_bytes)
        mv = memoryview(buf)

        for k in load_keys:
            meta = header[k]
            src_dtype = dtype_map[meta["dtype"]]
            elem_size = torch.tensor([], dtype=src_dtype).element_size()
            shape = tuple(meta["shape"])
            start_off, end_off = meta["data_offsets"]
            total_bytes = end_off - start_off

            target_dt = torch_dtype if src_dtype.is_floating_point else src_dtype
            g = torch.empty(shape, dtype=target_dt, device=device_map)
            g_flat = g.reshape(-1)
            fh.seek(data_base + start_off)
            rem = total_bytes
            elem_pos = 0
            while rem > 0:
                to_read = min(rem, chunk_bytes)
                n_read = fh.readinto(mv[:to_read])
                if not n_read:
                    raise RuntimeError(f"Unexpected EOF reading {k} from {st_path}")
                n_elems = n_read // elem_size
                cpu_chunk = torch.frombuffer(mv[:n_read], dtype=src_dtype)
                g_flat[elem_pos : elem_pos + n_elems].copy_(cpu_chunk)
                elem_pos += n_elems
                rem -= n_read

            parts = k.split(".")
            sub: Any = model
            for p in parts[:-1]:
                sub = getattr(sub, p)
            attr = parts[-1]
            if attr in sub._parameters:
                sub._parameters[attr] = torch.nn.Parameter(g, requires_grad=False)
            else:
                sub._buffers[attr] = g

    # Materialize any remaining meta buffers if present
    for mod in model.modules():
        for bname, bval in list(mod._buffers.items()):
            if bval is not None and getattr(bval, "device", None) is not None and bval.device.type == "meta":
                mod._buffers[bname] = torch.zeros(bval.shape, dtype=torch_dtype, device=device_map)

    model.lm_head.weight = lm.embed_tokens.weight
    model.eval()
    return model


def _install_gemma4_hook() -> None:
    try:
        from transformers import Gemma4ForConditionalGeneration
    except Exception:
        return

    orig_from_pretrained = Gemma4ForConditionalGeneration.from_pretrained

    @classmethod  # type: ignore[misc]
    def _patched_from_pretrained(cls: Any, pretrained_model_name_or_path: Any, *model_args: Any, **kwargs: Any) -> Any:
        device_map = kwargs.get("device_map", None)
        torch_dtype = kwargs.get("torch_dtype", torch.bfloat16)
        token = kwargs.get("token", None)
        model_path_str = str(pretrained_model_name_or_path)
        if (
            os.name == "nt"
            and isinstance(device_map, str)
            and device_map.startswith("cuda")
            and (Path(model_path_str) / "model.safetensors").is_file()
        ):
            return _stream_full_gemma4_win_cuda(
                model_id=model_path_str,
                torch_dtype=torch_dtype,
                device_map=device_map,
                token=token,
            )
        return orig_from_pretrained(pretrained_model_name_or_path, *model_args, **kwargs)

    Gemma4ForConditionalGeneration.from_pretrained = _patched_from_pretrained


_install_gemma4_hook()
