import os
import sys
import json
import hashlib
import time
from pathlib import Path
import numpy as np
import torch
import torch.multiprocessing as mp

sys.path.append('/home/shoon/cts_e1')
from cts.backbone.gemma_adapter import GemmaCTSBackbone
from cts.model.gemma_loader import load_gemma4_e4b
from cts.train.lora_compat import apply_paper_lora
from cts.routing.sparse_moe_ref import routing_weights, sparse_module_weights

BASE_REV = '58c4d7b5cbe175834bd5cde6fcdbe0cfcf739377'
BASE_SNAPSHOT = f'/home/shoon/.cache/huggingface/hub/models--google--gemma-4-e4b/snapshots/{BASE_REV}'
JSONL_PATH = '/home/shoon/cts_e1/data/stage2/math_train_prompts_5000.jsonl'
FROZEN_PATH = '/home/shoon/checkpoints/m1_final_frozen.pt'

SAMPLE_INDICES = [0, 4, 8, 12, 16]
SEEDS_D1 = [2030, 2031, 2032]
SEEDS_D2 = [2040, 2041, 2042]
SEEDS_D3 = [2050, 2051, 2052]
BETAS = [0.0, 0.001, 0.005, 0.01, 0.05, 0.10]
K_LATENT = 64
SIGMA_NOISE = 0.020
NFE_STEPS = 300
RUN_ID = '20260902_1652'

def get_model(device_str):
    m, tok = load_gemma4_e4b(model_id=BASE_SNAPSHOT, device_map=device_str, torch_dtype=torch.bfloat16)
    bb = GemmaCTSBackbone(m, tok)
    apply_paper_lora(bb, rank=8, target_modules=('q_proj', 'v_proj', 'o_proj'), dropout=0.0, require_match=False, verbose=False)
    ckpt = torch.load(FROZEN_PATH, map_location='cpu')
    sd = ckpt.get('backbone_state_dict', ckpt)
    new_sd = {('routing_proj.parametrizations.weight.original' if k == 'routing_proj' else k): v for k, v in sd.items()}
    bb.load_state_dict(new_sd, strict=True)
    bb.eval()
    return bb

def get_dataset():
    with open(JSONL_PATH, 'r', encoding='utf-8') as f:
        return [json.loads(l) for l in f if l.strip()]

def analyze_trajectory_exact(z_traj, res_traj):
    last50_res = np.array(res_traj[-50:])
    std_res = float(np.std(last50_res))
    mean_res = float(np.mean(last50_res))
    
    z_k = z_traj[-3]
    z_k1 = z_traj[-2]
    z_k2 = z_traj[-1]
    norm_k1_k = float(torch.norm(z_k1 - z_k).item())
    norm_k2_k = float(torch.norm(z_k2 - z_k).item())
    
    ruler_b_count = 0
    consec = 0
    for idx, r_val in enumerate(res_traj):
        z_norm = float(torch.norm(z_traj[idx]).item())
        rel_r = r_val / max(z_norm, 1.0)
        if rel_r < 5e-3:
            consec += 1
            if consec >= 100:
                ruler_b_count = 1
        else:
            consec = 0
    passed_ruler_b = (ruler_b_count > 0)
    passed_c15_abs = (res_traj[-1] < 1e-3)
    
    detected_p = 1
    period_type = "non_periodic_drift"
    
    if std_res < 1e-4:
        detected_p = 1
        period_type = "stationary_fixed_point"
    else:
        best_p = 1
        min_p_diff = 1e9
        for test_p in range(2, 11):
            diffs = [abs(last50_res[i] - last50_res[i - test_p]) for i in range(test_p, len(last50_res))]
            mean_diff = float(np.mean(diffs))
            if mean_diff < min_p_diff:
                min_p_diff = mean_diff
                best_p = test_p
        if min_p_diff < 0.05 * std_res or min_p_diff < 1.0:
            detected_p = best_p
            period_type = f"{detected_p}_step_periodic_orbit"
        else:
            if norm_k2_k > 1.8 * norm_k1_k:
                period_type = "monotonic_drift"
            else:
                period_type = "quasi_periodic_or_decay"
                
    if detected_p > 1:
        z_rep = torch.stack(z_traj[-detected_p:]).mean(dim=0)
    else:
        z_rep = z_traj[-1]
        
    return {
        "period": detected_p,
        "period_type": period_type,
        "z_rep": z_rep,
        "z_last": z_traj[-1],
        "norm_k1_k": norm_k1_k,
        "norm_k2_k": norm_k2_k,
        "final_res": res_traj[-1],
        "mean_last50_res": mean_res,
        "std_last50_res": std_res,
        "passed_ruler_b": passed_ruler_b,
        "passed_c15_abs": passed_c15_abs,
        "last50_res": last50_res.tolist()
    }

def run_task8b_worker(q_idx, gpu_id, out_dict_path):
    os.environ["CUDA_VISIBLE_DEVICES"] = str(gpu_id)
    device = torch.device("cuda:0")
    print(f"[Task 8b Worker Q#{q_idx:02d}] Starting on physical GPU {gpu_id}...", flush=True)
    
    dataset = get_dataset()
    bb = get_model("cuda:0")
    d = bb.hidden_size
    w_g = bb.routing_matrix().to(device=device, dtype=torch.float32)
    
    prompt = dataset[q_idx]['prompt']
    ctx = bb.encode_context(prompt)
    if hasattr(ctx, "to"):
        ctx = ctx.to(device=device)
        
    with torch.no_grad():
        z_root = bb.root_fwdpass(ctx, K=K_LATENT, output_dtype=torch.float32).to(device=device)
        
        # Depth 1: 3 seeds from z_root
        d1_reps = {}
        d1_stats = {}
        for s1 in SEEDS_D1:
            torch.manual_seed(s1)
            z_cur = (z_root + torch.randn(K_LATENT, d, device=device, dtype=torch.float32) * SIGMA_NOISE).clone()
            z_traj, res_traj = [], []
            for step_i in range(1, NFE_STEPS + 1):
                alpha = routing_weights(z_cur.float(), w_g.to(z_cur.device), 1.0)
                f_weights = sparse_module_weights(alpha, 3)
                sel_ids = torch.sort(torch.topk(f_weights.reshape(-1), 3).indices.to(dtype=torch.long)).values
                r_ids = [int(x) for x in sel_ids.detach().cpu().tolist()]
                ex = {"top_k": 3, "deq_map_mode": bb.deq_map_mode, "routing_module_ids": r_ids, "routing_module_ids_tensor": sel_ids}
                prepare_hook = getattr(bb, "prepare_deq_context", None)
                if callable(prepare_hook):
                    ex["eq3_static_inputs"] = prepare_hook(z_cur, ctx, r_ids)
                z_next = bb.deq_step(z_cur, ctx, f_weights, ex).float()
                diff = torch.norm(z_next - z_cur).item()
                res_traj.append(diff)
                z_traj.append(z_next.cpu())
                z_cur = z_next
            st = analyze_trajectory_exact(z_traj, res_traj)
            d1_reps[s1] = st["z_rep"]
            d1_stats[s1] = st
            
        # Depth 2: 9 seeds
        d2_reps = {}
        d2_stats = {}
        for s1 in SEEDS_D1:
            z_base_d1 = d1_reps[s1].to(device=device)
            for s2 in SEEDS_D2:
                torch.manual_seed(s2)
                z_cur = (z_base_d1 + torch.randn(K_LATENT, d, device=device, dtype=torch.float32) * SIGMA_NOISE).clone()
                z_traj, res_traj = [], []
                for step_i in range(1, NFE_STEPS + 1):
                    alpha = routing_weights(z_cur.float(), w_g.to(z_cur.device), 1.0)
                    f_weights = sparse_module_weights(alpha, 3)
                    sel_ids = torch.sort(torch.topk(f_weights.reshape(-1), 3).indices.to(dtype=torch.long)).values
                    r_ids = [int(x) for x in sel_ids.detach().cpu().tolist()]
                    ex = {"top_k": 3, "deq_map_mode": bb.deq_map_mode, "routing_module_ids": r_ids, "routing_module_ids_tensor": sel_ids}
                    prepare_hook = getattr(bb, "prepare_deq_context", None)
                    if callable(prepare_hook):
                        ex["eq3_static_inputs"] = prepare_hook(z_cur, ctx, r_ids)
                    z_next = bb.deq_step(z_cur, ctx, f_weights, ex).float()
                    diff = torch.norm(z_next - z_cur).item()
                    res_traj.append(diff)
                    z_traj.append(z_next.cpu())
                    z_cur = z_next
                st = analyze_trajectory_exact(z_traj, res_traj)
                d2_reps[(s1, s2)] = st["z_rep"]
                d2_stats[(s1, s2)] = st

        # Depth 3: 27 seeds
        d3_reps = {}
        d3_stats = {}
        for s1 in SEEDS_D1:
            for s2 in SEEDS_D2:
                z_base_d2 = d2_reps[(s1, s2)].to(device=device)
                for s3 in SEEDS_D3:
                    torch.manual_seed(s3)
                    z_cur = (z_base_d2 + torch.randn(K_LATENT, d, device=device, dtype=torch.float32) * SIGMA_NOISE).clone()
                    z_traj, res_traj = [], []
                    for step_i in range(1, NFE_STEPS + 1):
                        alpha = routing_weights(z_cur.float(), w_g.to(z_cur.device), 1.0)
                        f_weights = sparse_module_weights(alpha, 3)
                        sel_ids = torch.sort(torch.topk(f_weights.reshape(-1), 3).indices.to(dtype=torch.long)).values
                        r_ids = [int(x) for x in sel_ids.detach().cpu().tolist()]
                        ex = {"top_k": 3, "deq_map_mode": bb.deq_map_mode, "routing_module_ids": r_ids, "routing_module_ids_tensor": sel_ids}
                        prepare_hook = getattr(bb, "prepare_deq_context", None)
                        if callable(prepare_hook):
                            ex["eq3_static_inputs"] = prepare_hook(z_cur, ctx, r_ids)
                        z_next = bb.deq_step(z_cur, ctx, f_weights, ex).float()
                        diff = torch.norm(z_next - z_cur).item()
                        res_traj.append(diff)
                        z_traj.append(z_next.cpu())
                        z_cur = z_next
                    st = analyze_trajectory_exact(z_traj, res_traj)
                    d3_reps[(s1, s2, s3)] = st["z_rep"]
                    d3_stats[(s1, s2, s3)] = st

    out_data = {
        "q_idx": q_idx,
        "z_root": z_root.cpu(),
        "d1_reps": {str(k): v for k, v in d1_reps.items()},
        "d1_stats": {str(k): {k2: v2 for k2, v2 in v.items() if k2 != "z_rep" and k2 != "z_last"} for k, v in d1_stats.items()},
        "d2_reps": {f"{k[0]}_{k[1]}": v for k, v in d2_reps.items()},
        "d2_stats": {f"{k[0]}_{k[1]}": {k2: v2 for k2, v2 in v.items() if k2 != "z_rep" and k2 != "z_last"} for k, v in d2_stats.items()},
        "d3_reps": {f"{k[0]}_{k[1]}_{k[2]}": v for k, v in d3_reps.items()},
        "d3_stats": {f"{k[0]}_{k[1]}_{k[2]}": {k2: v2 for k2, v2 in v.items() if k2 != "z_rep" and k2 != "z_last"} for k, v in d3_stats.items()},
    }
    torch.save(out_data, out_dict_path)
    print(f"[Task 8b Worker Q#{q_idx:02d}] Finished and saved to {out_dict_path}", flush=True)

# ----------------- Task 10 Workers (Beta injection) -----------------
def run_task10_worker_a(gpu_id, out_dict_path):
    os.environ["CUDA_VISIBLE_DEVICES"] = str(gpu_id)
    device = torch.device("cuda:0")
    print(f"[Task 10 Worker A (F-3)] Starting on physical GPU {gpu_id}...", flush=True)
    
    dataset = get_dataset()
    bb = get_model("cuda:0")
    d = bb.hidden_size
    w_g = bb.routing_matrix().to(device=device, dtype=torch.float32)
    results = {}
    
    with torch.no_grad():
        for q_idx in SAMPLE_INDICES:
            prompt = dataset[q_idx]['prompt']
            ctx = bb.encode_context(prompt)
            if hasattr(ctx, "to"):
                ctx = ctx.to(device=device)
            z_src = bb.root_fwdpass(ctx, K=K_LATENT, output_dtype=torch.float32).to(device=device)
            
            for beta in BETAS:
                for seed in SEEDS_D1:
                    torch.manual_seed(seed)
                    z_cur = (torch.randn(K_LATENT, d, device=device, dtype=torch.float32) * SIGMA_NOISE).clone()
                    z_traj, res_traj = [], []
                    for step_i in range(1, NFE_STEPS + 1):
                        alpha = routing_weights(z_cur.float(), w_g.to(z_cur.device), 1.0)
                        f_weights = sparse_module_weights(alpha, 3)
                        sel_ids = torch.sort(torch.topk(f_weights.reshape(-1), 3).indices.to(dtype=torch.long)).values
                        r_ids = [int(x) for x in sel_ids.detach().cpu().tolist()]
                        ex = {"top_k": 3, "deq_map_mode": bb.deq_map_mode, "routing_module_ids": r_ids, "routing_module_ids_tensor": sel_ids}
                        prepare_hook = getattr(bb, "prepare_deq_context", None)
                        if callable(prepare_hook):
                            ex["eq3_static_inputs"] = prepare_hook(z_cur, ctx, r_ids)
                        z_next = (bb.deq_step(z_cur, ctx, f_weights, ex).float() + beta * z_src).float()
                        diff = torch.norm(z_next - z_cur).item()
                        res_traj.append(diff)
                        z_traj.append(z_next.cpu())
                        z_cur = z_next
                    st = analyze_trajectory_exact(z_traj, res_traj)
                    results[f"q{q_idx}_b{beta}_s{seed}"] = {
                        "z_rep": st["z_rep"],
                        "stats": {k: v for k, v in st.items() if k != "z_rep" and k != "z_last"},
                        "dist_to_src": float(torch.norm(st["z_rep"] - z_src.cpu()).item())
                    }
    torch.save(results, out_dict_path)
    print(f"[Task 10 Worker A (F-3)] Finished and saved to {out_dict_path}", flush=True)

def run_task10_worker_b(gpu_id, out_dict_path):
    os.environ["CUDA_VISIBLE_DEVICES"] = str(gpu_id)
    device = torch.device("cuda:0")
    print(f"[Task 10 Worker B (F-6)] Starting on physical GPU {gpu_id}...", flush=True)
    
    dataset = get_dataset()
    bb = get_model("cuda:0")
    d = bb.hidden_size
    w_g = bb.routing_matrix().to(device=device, dtype=torch.float32)
    results = {}
    
    with torch.no_grad():
        for q_idx in SAMPLE_INDICES:
            prompt = dataset[q_idx]['prompt']
            ctx = bb.encode_context(prompt)
            if hasattr(ctx, "to"):
                ctx = ctx.to(device=device)
            z_src = bb.root_fwdpass(ctx, K=K_LATENT, output_dtype=torch.float32).to(device=device)
            
            for beta in BETAS:
                for seed in SEEDS_D1:
                    torch.manual_seed(seed)
                    z_cur = (z_src + torch.randn(K_LATENT, d, device=device, dtype=torch.float32) * SIGMA_NOISE).clone()
                    z_traj, res_traj = [], []
                    for step_i in range(1, NFE_STEPS + 1):
                        alpha = routing_weights(z_cur.float(), w_g.to(z_cur.device), 1.0)
                        f_weights = sparse_module_weights(alpha, 3)
                        sel_ids = torch.sort(torch.topk(f_weights.reshape(-1), 3).indices.to(dtype=torch.long)).values
                        r_ids = [int(x) for x in sel_ids.detach().cpu().tolist()]
                        ex = {"top_k": 3, "deq_map_mode": bb.deq_map_mode, "routing_module_ids": r_ids, "routing_module_ids_tensor": sel_ids}
                        prepare_hook = getattr(bb, "prepare_deq_context", None)
                        if callable(prepare_hook):
                            ex["eq3_static_inputs"] = prepare_hook(z_cur, ctx, r_ids)
                        z_next = (bb.deq_step(z_cur, ctx, f_weights, ex).float() + beta * z_src).float()
                        diff = torch.norm(z_next - z_cur).item()
                        res_traj.append(diff)
                        z_traj.append(z_next.cpu())
                        z_cur = z_next
                    st = analyze_trajectory_exact(z_traj, res_traj)
                    results[f"q{q_idx}_b{beta}_s{seed}"] = {
                        "z_rep": st["z_rep"],
                        "stats": {k: v for k, v in st.items() if k != "z_rep" and k != "z_last"},
                        "dist_to_src": float(torch.norm(st["z_rep"] - z_src.cpu()).item())
                    }
    torch.save(results, out_dict_path)
    print(f"[Task 10 Worker B (F-6)] Finished and saved to {out_dict_path}", flush=True)

def main():
    mp.set_start_method("spawn", force=True)
    
    # Fully saturated 7-GPU allocation:
    # GPU 0, 1, 2, 3, 5: Task 8b Questions #00, #04, #08, #12, #16 (39 runs each)
    # GPU 6: Task 10 (a) F-3 beta sweep (90 runs)
    # GPU 7: Task 10 (b) F-6 beta sweep (90 runs)
    gpu_map_8b = {0: 0, 4: 1, 8: 2, 12: 3, 16: 5}
    temp_files_8b = {}
    processes = []
    
    for q_idx, gpu_id in gpu_map_8b.items():
        out_p = f"/home/shoon/cts_e1/results/auto24h/task8b_q{q_idx:02d}_{RUN_ID}.pt"
        temp_files_8b[q_idx] = out_p
        p = mp.Process(target=run_task8b_worker, args=(q_idx, gpu_id, out_p))
        p.start()
        processes.append(p)
        time.sleep(1.0)
        
    out_p_10a = f"/home/shoon/cts_e1/results/auto24h/task10a_results_{RUN_ID}.pt"
    p10a = mp.Process(target=run_task10_worker_a, args=(6, out_p_10a))
    p10a.start()
    processes.append(p10a)
    time.sleep(1.0)
    
    out_p_10b = f"/home/shoon/cts_e1/results/auto24h/task10b_results_{RUN_ID}.pt"
    p10b = mp.Process(target=run_task10_worker_b, args=(7, out_p_10b))
    p10b.start()
    processes.append(p10b)
    
    for p in processes:
        p.join()
        
    print("\nAll 7 GPU workers for Task 8b and Task 10 completed successfully!", flush=True)

if __name__ == '__main__':
    main()
