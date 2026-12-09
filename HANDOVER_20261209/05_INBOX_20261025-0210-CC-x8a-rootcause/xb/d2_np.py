#!/usr/bin/env python3
"""D2: existing-model inference only; no sampling, training, or grading.

One checkpoint and one split per invocation. Same fixed token prefix/answer
span for matched, shuffled and none. Start with max_items=2, one free GPU.
"""
import argparse
import hashlib
import importlib
import json
import os
from pathlib import Path
import sys
import time

import torch
from d2_helpers import target_tokens, answer_nll, token_hash, donor_map, paired_summary
from x8b_runtime import load_selected_records, reserve_outputs, verify_module_sources


def sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for block in iter(lambda:f.read(1<<20),b''): h.update(block)
    return h.hexdigest()


def ids_at(path):
    with open(path,encoding='utf-8-sig') as f: j=json.load(f)
    return [int(q) for q in (j['indices'] if isinstance(j,dict) else j)]


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--source_root',type=Path,required=True)
    ap.add_argument('--stage_dir',type=Path,required=True)
    ap.add_argument('--split',choices=['train','dev'],required=True)
    ap.add_argument('--checkpoint',type=Path,required=True)
    ap.add_argument('--latents',type=Path,required=True)
    ap.add_argument('--targets',type=Path,required=True,help='fixed pure C_fmt generations for this split')
    ap.add_argument('--prefix_mode',choices=['own','empty'],default='own')
    ap.add_argument('--prompt_mode',choices=['full','empty'],default='full',help='empty: problem text removed (format instruction only)')
    ap.add_argument('--max_items',type=int,default=2)
    ap.add_argument('--gen_budget',type=int,default=480)
    ap.add_argument('--max_seq_len',type=int,default=1536)
    ap.add_argument('--device',default='cuda:0')
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args()
    if not 1 <= a.max_items <= 200: raise ValueError('max_items must be in [1,200]')
    reserve_outputs([a.out,a.out.with_suffix('.summary.json')])
    # Exact imports resolved and checked before model load. Preserve caller CWD.
    sys.path.insert(0,str(a.source_root.resolve()))
    sys.path.insert(0,str((a.source_root/'scripts').resolve()))
    sys.path.insert(0,str(a.stage_dir.resolve()))
    from g2v3_m3_full_train import load_tokenizer, DEFAULT_PURE_GEMMA_SNAPSHOT
    from g2v3_m3_eval_latents_v2 import extract_tensor
    from g2v9_xattn import LatentXAttnBridge
    from g2v9_train import build_prompt_ids
    from g2v10_train import gold_answer, build_target_text, CONNECTOR
    from cts.model.gemma_loader import load_gemma4_e4b
    expected=json.loads(Path(__file__).with_name('candidate').joinpath('expected_sources.json').read_text())
    for module_name in expected:
        importlib.import_module(module_name)
    observed=verify_module_sources(sys.modules,expected)
    order_path=a.source_root / ('configs/s7_train_993.json' if a.split=='train' else 'results_s7/p6_item_order.json')
    expected_order={'train':'3088a153f1d7ffabf77423a9354cd97795b9dae2daa7f429255bacfd4293784c','dev':'6c76ddb7cc4a1ee901291eee76ed99763ec5ebfec202cb30ba17f9bcee487e7c'}
    if sha(order_path) != expected_order[a.split]: raise ValueError('authorized order hash mismatch')
    input_paths=[order_path,a.checkpoint,a.latents,a.targets]
    input_sha_before={str(p):sha(p) for p in input_paths}
    order=ids_at(order_path); donors=donor_map(order)
    chosen=order[:a.max_items]
    records=load_selected_records(a.source_root/'data/stage2/math_train_prompts_5000.jsonl', chosen)
    own={}
    with a.targets.open(encoding='utf-8') as f:
        for line in f:
            if not line.strip(): continue
            row=json.loads(line); q=int(row['id'])
            if q not in chosen: continue
            if q in own: raise ValueError(f'duplicate target {q}')
            own[q]=row
    tok=load_tokenizer(); prepared=[]; skipped=[]
    for q in chosen:
        if q not in own or not own[q].get('generation','').strip():
            skipped.append({'id':q,'reason':'missing_own_target'}); continue
        gold=gold_answer(records[q]['solution'])
        if gold is None:
            skipped.append({'id':q,'reason':'no_gold_box'}); continue
        pre,box,post,mode=build_target_text(own[q]['generation'].strip(),gold,own[q].get('stop_id') is not None)
        if a.prefix_mode=='empty': pre,post='',''
        target=target_tokens(tok,pre,box,post,mode,a.gen_budget,tok.eos_token_id,CONNECTOR)
        if target is None:
            skipped.append({'id':q,'reason':'target_budget'}); continue
        sids,span=target; pids=build_prompt_ids(tok,records[q]['prompt'] if a.prompt_mode=='full' else '')
        ids=pids+sids; positions=[len(pids)+i for i in span]
        if len(ids)>a.max_seq_len:
            skipped.append({'id':q,'reason':'sequence_budget'}); continue
        prepared.append((q,ids,positions))
    if not prepared: raise ValueError('no eligible diagnostic items')
    # No model parameters are ever updated. Existing checkpoints are read-only.
    ck=torch.load(a.checkpoint,map_location='cpu',weights_only=True)
    zdict=torch.load(a.latents,map_location='cpu',mmap=True,weights_only=True)
    gem,_=load_gemma4_e4b(model_id=DEFAULT_PURE_GEMMA_SNAPSHOT,device_map=a.device,torch_dtype=torch.bfloat16,offload_vision_audio=True)
    gem.eval()
    for p in gem.parameters(): p.requires_grad_(False)
    lm,head,emb=gem.model.language_model,gem.lm_head,gem.model.language_model.embed_tokens
    br=LatentXAttnBridge(ck['layers']).to(a.device).float()
    br.load_state_dict(ck['bridge_state'],strict=True); br.eval()
    for p in br.parameters(): p.requires_grad_(False)
    results=[]; began=time.time()
    def forward(ids):
        x=torch.tensor(ids,device=emb.weight.device).unsqueeze(0)
        pli=lm.get_per_layer_inputs(x,None) if hasattr(lm,'get_per_layer_inputs') else None
        output=lm(inputs_embeds=emb(x),use_cache=False,return_dict=True,**({'per_layer_inputs':pli} if pli is not None else {}))
        return x,output.last_hidden_state
    try:
        with torch.inference_mode(), a.out.open('x',encoding='utf-8',newline='\n') as f:
            q0,ids0,pos0=prepared[0]
            x0,h0=forward(ids0); base_nll=answer_nll(head,h0,x0,pos0)
            br.attach(lm); br.set_latent(None)
            x1,h1=forward(ids0)
            if not torch.equal(h0,h1): raise RuntimeError('none hook differs from unhooked base')
            del x0,h0,x1,h1
            for index,(q,ids,positions) in enumerate(prepared):
                values={}; conds=['matched','shuffled','none']
                conds=conds[index%3:]+conds[:index%3]
                for cond in conds:
                    if cond=='none': br.set_latent(None)
                    else:
                        latent_id=q if cond=='matched' else donors[q]
                        z=extract_tensor(zdict,latent_id)
                        if z is None: raise ValueError(f'missing latent {latent_id}')
                        br.set_latent(z.float().reshape(64,2560).to(a.device))
                    x,h=forward(ids); values[cond]=answer_nll(head,h,x,positions)
                    del x,h
                row={'id':q,'shuffled_latent_id':donors[q],'token_ids_sha256':token_hash(ids),'prefix_ids_sha256':token_hash(ids[:positions[0]]),'sequence_tokens':len(ids),'answer_positions':positions,'condition_order':conds,'answer_nll':values}
                row['paired_differences_nats'] = {
                    'matched-minus-shuffled': values['matched']['mean'] - values['shuffled']['mean'],
                    'matched-minus-none': values['matched']['mean'] - values['none']['mean'],
                }
                f.write(json.dumps(row)+'\n'); f.flush(); results.append(row)
                print(f'[D2] {index+1}/{len(prepared)} elapsed={time.time()-began:.1f}s',flush=True)
    finally:
        br.set_latent(None); br.detach()
    input_sha_after={str(p):sha(p) for p in input_paths}
    if input_sha_after != input_sha_before: raise RuntimeError('diagnostic input changed during run')
    summary={'scope':'diagnostic conditional NLL, not free generation accuracy or proof of memorization','split':a.split,'prefix_mode':a.prefix_mode,'prompt_mode':a.prompt_mode,'selection':'first max_items in locked full split order before skips; shuffle uses full order','selected_ids':chosen,'skipped':skipped,'n':len(results),'paired':paired_summary(results),'none_identity_check':'bit_exact_hidden_on_first_item','unhooked_first_answer_nll':base_nll,'elapsed_seconds':time.time()-began,'sources':observed,'torch_version':torch.__version__,'input_sha256':input_sha_before,'input_hashes_unchanged':True,'output_sha256':sha(a.out)}
    with a.out.with_suffix('.summary.json').open('x',encoding='utf-8') as f: json.dump(summary,f,indent=2)
    print('[D2-DONE]',str(a.out),flush=True)


if __name__=='__main__': main()
