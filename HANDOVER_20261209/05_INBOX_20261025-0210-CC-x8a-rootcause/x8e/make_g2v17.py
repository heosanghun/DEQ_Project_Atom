import io

src = io.open("../../OUTBOX/20261025-X8DS-CANDIDATE/g2v15_x8ds_train.py", encoding="utf-8").read()


def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, (old[:70], n)
    src = src.replace(old, new)


rep('"""X8DS controlled FP-scale candidate', '''"""g2v17_x8e_train.py (CC 2026-10-26) = g2v15_x8ds_train.py (0f9440cd...) + ONE added objective (X8E, PREREG-X8E-20261026):
auxiliary answer-property heads on the DEQ output z_out. feat = layer_norm([mean_slots(z_out), std_slots(z_out)]) (5120);
linear heads: answer_type(3: fraction/integer/other), answer_logmag(3: train tertiles of log10(|a|+1), integer answers only),
answer_parity(2, integer answers only). l_aux = mean CE over the heads defined for the item; loss += aux_lambda*l_aux/batch_size.
Heads have their OWN optimizer (AdamW lr aux_lr) so the DEQ-only optimizer guard is unchanged; heads are created inside
torch.random.fork_rng so the global RNG stream is untouched; aux_lambda=0 creates no heads and runs the g2v15 path unchanged.
Original docstring follows.
X8DS controlled FP-scale candidate''')
rep('    ap.add_argument("--fp_scale_mode", choices=["legacy", "undamped_previous"], required=True)\n',
    '    ap.add_argument("--fp_scale_mode", choices=["legacy", "undamped_previous"], required=True)\n'
    '    ap.add_argument("--aux_lambda", type=float, default=0.0); ap.add_argument("--aux_lr", type=float, default=1e-3)\n')
rep('for name in ("g2v15_x8ds_train.py",', 'for name in ("g2v17_x8e_train.py",')
rep('    items = [q for q in items_all if q in T]\n    print(f"[DATA]', '''    items = [q for q in items_all if q in T]
    AUX, aux_cuts = aux_labels(recs, items)
    print(f"[AUX] labels type {sum(v[0] >= 0 for v in AUX.values())} mag {sum(v[1] >= 0 for v in AUX.values())} par {sum(v[2] >= 0 for v in AUX.values())} cuts {aux_cuts}", flush=True)
    print(f"[DATA]''')
rep('''    update_telemetry = []
    for step in range(a.max_steps):''', '''    update_telemetry = []
    aux_heads, opt_aux = None, None
    if a.aux_lambda > 0:
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(a.seed + 31337)
            aux_heads = torch.nn.ModuleDict({"atype": torch.nn.Linear(5120, 3), "amag": torch.nn.Linear(5120, 3), "apar": torch.nn.Linear(5120, 2)})
        aux_heads.to(dev).float()
        opt_aux = torch.optim.AdamW(aux_heads.parameters(), lr=a.aux_lr, weight_decay=0.01)
        print(f"[AUX] heads {sum(p.numel() for p in aux_heads.parameters()):,} params, lambda {a.aux_lambda}, lr {a.aux_lr}", flush=True)
    for step in range(a.max_steps):''')
rep('''        opt.zero_grad(set_to_none=True); bl = 0.0; bl_fp = 0.0; ans_sum = 0.0; ans_n = 0; any_grad = False; res_all = []''',
    '''        opt.zero_grad(set_to_none=True); bl = 0.0; bl_fp = 0.0; ans_sum = 0.0; ans_n = 0; any_grad = False; res_all = []
        if opt_aux is not None: opt_aux.zero_grad(set_to_none=True)
        aux_sum, aux_n, aux_hit, aux_cnt = 0.0, 0, 0, 0''')
rep('''            loss = (l_read + a.lambda_fp * l_fp) / a.batch_size''', '''            loss = (l_read + a.lambda_fp * l_fp) / a.batch_size
            if aux_heads is not None:
                feat = F.layer_norm(torch.cat([z_out.float().mean(0), z_out.float().std(0)]), (5120,))
                terms = []
                for hk, yi in zip(("atype", "amag", "apar"), AUX[q]):
                    if yi >= 0:
                        lg_a = aux_heads[hk](feat).unsqueeze(0)
                        terms.append(F.cross_entropy(lg_a, torch.tensor([yi], device=dev)))
                        aux_hit += int(int(lg_a.argmax()) == yi); aux_cnt += 1
                if terms:
                    l_aux = torch.stack(terms).mean()
                    if not bool(torch.isfinite(l_aux)): raise RuntimeError(f"non-finite aux loss step {step} item {q}")
                    loss = loss + a.aux_lambda * l_aux / a.batch_size
                    aux_sum += float(l_aux.detach()); aux_n += 1''')
rep('''            torch.nn.utils.clip_grad_norm_(clip_params, 1.0); opt.step(); n_updates += 1''', '''            torch.nn.utils.clip_grad_norm_(clip_params, 1.0); opt.step(); n_updates += 1
            if opt_aux is not None:
                torch.nn.utils.clip_grad_norm_(list(aux_heads.parameters()), 1.0); opt_aux.step()''')
rep('''        tel.append({"step": step, "loss": bl, "ans_ce": bl_ans, "l_fp": bl_fp, "res_mean": float(np.mean(res_all)) if res_all else None})''',
    '''        tel.append({"step": step, "loss": bl, "ans_ce": bl_ans, "l_fp": bl_fp, "res_mean": float(np.mean(res_all)) if res_all else None,
                    "aux_loss": aux_sum / aux_n if aux_n else None, "aux_acc": aux_hit / aux_cnt if aux_cnt else None})''')
rep('''            print(f"[Step {step:4d}] loss {bl:.4f}''', '''            print(f"[Step {step:4d}] aux {(aux_sum / aux_n) if aux_n else float('nan'):.4f} loss {bl:.4f}''')
rep('''"experiment": experiment_tag(a.fp_scale_mode), "bridge_init": a.bridge_init, "bridge_init_sha256": bridge_init_sha, "freeze_bridge": a.freeze_bridge, "repair_contract": repair_contract, "own_sources": own_sources}, a.out_deq)''',
    '''"experiment": ("X8E-T" if a.aux_lambda > 0 else experiment_tag(a.fp_scale_mode)), "bridge_init": a.bridge_init, "bridge_init_sha256": bridge_init_sha, "freeze_bridge": a.freeze_bridge, "repair_contract": repair_contract, "own_sources": own_sources, "aux_lambda": a.aux_lambda, "aux_lr": a.aux_lr, "aux_cuts": aux_cuts, "aux_heads_state": ({k: v.detach().cpu() for k, v in aux_heads.state_dict().items()} if aux_heads is not None else None)}, a.out_deq)''')
rep('''"telemetry": tel, "frozen_reader_check": frozen_reader_check,''', '''"telemetry": tel, "aux_lambda": a.aux_lambda, "aux_lr": a.aux_lr, "aux_cuts": aux_cuts, "frozen_reader_check": frozen_reader_check,''')

AUXFN = r'''def _last_boxed(s):
    i = s.rfind("\\boxed{")
    if i < 0:
        return None
    j = k = i + len("\\boxed{"); depth = 1
    while k < len(s) and depth:
        depth += {"{": 1, "}": -1}.get(s[k], 0); k += 1
    return s[j:k - 1] if depth == 0 else None


def aux_labels(recs, items):
    """Same definitions as info_probe.py (PREREG-INFO-PROBE): type fraction(0)/integer(1)/other(2); logmag tertiles with cuts
    from these TRAIN items; parity (integer answers only). -1 = undefined for this item."""
    raw = {}
    for q in items:
        ans = (_last_boxed(recs[q].get("solution", "")) or "")
        for t in ("\\!", ",", " ", "$", "^\\circ", "^{\\circ}"):
            ans = ans.replace(t, "")
        is_int = re.fullmatch(r"-?\d+", ans) is not None
        if is_int:
            typ = 1
        elif "\\frac" in ans or "\\dfrac" in ans or re.fullmatch(r"-?\d+/\d+", ans):
            typ = 0
        else:
            typ = 2
        raw[q] = (typ, (float(np.log10(abs(int(ans)) + 1)) if is_int else None), ((int(ans) % 2) if is_int else -1))
    mags = sorted(v[1] for v in raw.values() if v[1] is not None)
    cuts = (mags[len(mags) // 3], mags[2 * len(mags) // 3])
    out = {q: (t, (-1 if m is None else (0 if m <= cuts[0] else (1 if m <= cuts[1] else 2))), p) for q, (t, m, p) in raw.items()}
    return out, cuts


def main():'''
rep('def main():', AUXFN)
io.open("g2v17_x8e_train.py", "w", encoding="utf-8", newline="\n").write(src)
print("written")
