# Folder C (DEQ core/latest, 10 papers) — analysis report for CTS

(Subagent report, saved verbatim by CC. Main text of all 10 papers read in full; long proof/figure appendices of Response Renormalization pp.28–42, Certified Inference proofs, i-DEQ visual pages 32–45 skimmed.)

## Summary: CTS shows the lazy-identity-collapse signature; bypass + K=2 gradient best explain G1-pass / G2-fail

### Match with "The Equilibrium Is the Initialization" (Singh) [strong]
- z*' ≈ z_src, DEQ adds no information: Singh's solved equilibrium equals start to 1e-6, substitution gap 0.00 pp in 18/19 runs (p4–5).
- Frozen LM reads problem text directly: in the paper a direct context pathway makes "compute nothing" a stable optimum — gradient starvation (p7–8).
- G1 passing is trivial: "since the state never moves, solve precision is irrelevant" (p5).
- Aux heads moved DEQ features ≤0.005 while train acc rose: decoder learns to route around the module.
- Answer-loss training broke the fixed point while gain stayed content-free: matches the escape regime (divergence into co-adapted noise channel), §8 "trainability at the price of solver validity" (p5, p9).
- 5× more data did not change the 0.00 gap (Table 1) → weakens "small data" as main cause.
- Not yet run in CTS: T1 substitution, T3 iterations vs MATH level, T4 forced displacement (p9). CTS's G2 shuffle tests content, not computation. Do not use zeroed latents (zeroing is confounded, p8).

### Ranked root causes
1. Bypass → gradient starvation (strong analogy; Singh pp.7–10). DEAR avoids it because its decoder reads only the equilibrium (p5).
2. Lazy collapse onto an injection with no answer content: z_src from zero-vector positions; DEQ, DEAR, Implicit LMs inject the real encoded input every iteration (DEQ p6, DEAR p5, Implicit LMs p20).
3. K=2 unroll from a stale warm start trains a transient, not an equilibrium ("objective split", explains 0.51 residual). JFB descent guarantee assumes state at the current map's fixed point (Cor. 3.1 p5); Response Renormalization bounds truncation error by ‖(Jᵀ)^K‖ (p11); standard DEQ PPL 223–256 at 1–2 steps vs ~26 converged (C-DEQ Table 1); classical DEQ unstable even at 100 iterations (i-DEQ Fig.1). (~40 iterations to 0.01: subagent extrapolation.)
4. Warm start / path dependence: all papers start from z=0; Certified Inference shows a warm start can land on a different equilibrium with near-zero residual (p42).
5. Spectral norm on lora_A does not bound Lipschitz of F (Lipschitz-MDEQ Lemma 3.1); over-contraction gives cheap but less accurate equilibria (Table 1 p8); removing a weight constraint improved accuracy (Table 2 p9). Damping changes speed, not the fixed point.
6. Data/memorization secondary: DEAR fixed overfitting with 3–5× data (p22); Singh's 5× data did not fix collapse.

### Single-axis fixes
- (a) Run T1/T3/T4 first; expected under collapse: z_src substitution leaves accuracy unchanged.
- (b) Mask/truncate problem text in the LM; expected: matched−shuffled gap appears (speculative; Singh lists as future work).
- (c) JFB: solve to residual <0.01 under no_grad from z=0 or z_src (Anderson m=5 or ~40+ damped steps), backprop one differentiable step; keeps G1 during answer training; alone should not fix G2 (Singh used exact implicit gradients and still collapsed).
- (d) Phantom-gradient curriculum (alternative to c): (4+1) bounded, then (24+4) free, tol 0.05, λ=0.5; early LR reduction for transformer layers (Implicit LMs p6, p22–23); phantom beat full unrolled backprop (Fig.3).
- (e) Path-independence test: solve from 0, z_src, z*' with same weights; compare z* and reader outputs.
- (f) Inject projected prompt hidden states every iteration; expected: probes on z* reach at least BOW answer info.
- (g) DEAR random extra iterations P(s)=0.5^s against trivial 2-step equilibria (p7).
- (h) Jacobian regularization instead of ‖z2−z1‖ penalty.
- (i) Anderson or inertia (α=0.2) with restarts (i-DEQ).
- (j) Certified Inference loaded-Tikhonov liftability test on reader-logits vs DEQ params (§6–7); §2.2: well-conditioned equilibrium (G1) does not imply parameters can move outputs (G2).
- (k) For few-step inference, distill rather than truncate (C-DEQ λ1=0.8, λ2=0.05).

Caveats: no paper here demonstrates a cure for collapse under a bypass; gradient-estimator fixes support keeping G1, not G2. No paper studies a DEQ grafted onto a frozen pretrained LLM with a separate reader; Singh's frozen-DeBERTa setup is closest.

## Per-paper notes

### 1. The Equilibrium Is the Initialization (Singh 2026)
Method: port-Hamiltonian damped anchored update ε=0.05, anchor r_a=0.02 (0 in arm C); spectral clamp ≤0.95; Anderson m=5 cap 300, adaptive tol 1e-6..1e-1; IFT via adjoint Anderson (cap 100, tol 1e-4); learned feed-forward initializer from context; decoder MLP reads [h*; c_ctx; c_query] (bypass) (p3); AdamW 3e-4, wd 1e-4, clip 1.0 (p13).
Results: ‖h*−start‖=7e-7 (A); C identical; B (σ=2 noisy starts): displacement = noise norm 7.87 (p4, Fig.1). Substitution gap 0.00±0.00 all arms; context-only D 61.52% ≈ full 61.80%; 5× data E gap 0.00 (Table 1 p5). ProofWriter seed 3 blows up: displacement 171, substitution acc 32.6%, zeroing h* improves 81.77→83.23 (Table 2). Iterations vs BFS difficulty r=0.009, 99.9% at cap; accuracy flat across tolerances (p5). Never beats MLP (89.39±4.30 vs 90.39±0.33). Probe on h* at entropy floor (51.45%); forced displacement 61.8→56.1. Root cause: gradient starvation via direct pathway; near-identity init starts at "stay put" (p6–8). Zeroing confounded: +44/+19.5/0/+44/+39.5 pp (p8). Elementwise gate raised initializer gradient 10×; residuals 0.09→29.1 while probe 88.9% ("signal riding on divergence", p9). Protocol T1–T4 (p9). Limitation: tasks the direct pathway cannot solve may exert gradient pressure; untested (p10).

### 2. Deep Equilibrium Algorithmic Reasoning (Georgiev et al., NeurIPS 2024)
Method: H* = P(H*, U, E), H(0)=0, encoded inputs fed every step (p5); linear encode/decode, decoder reads only equilibrium; torchdeq Anderson, δ=0.1 fwd, δ/10 bwd; IFT + Jacobian reg (p7); least fixed point (first state passing threshold; lowest-residual choice made iterations grow, App. E); no hints; optional DP alignment loss (App. F); stuck "equilibrium in ~2 steps, gradients uninformative" minima fixed by GRANOLA norm + random extra iterations P(s)=0.5^s (p7); removed extra nonlinearity (App. D); latent 128, batch 32, Adam 3e-4, 100 epochs.
Results: 75.42% vs NAR 71.42%, learned termination 70.07%, Triplet-MPNN 77.58% (Table 1 p8); sort 86.9% vs 27.1%; binary search 59% (overfit, 95% train); alignment 59→77.3% (Table 2); fixed sampler 78.38%; 3–5× data closes overfitting (p22); CGP helps convergence, hurts OOD; stable, loss within 0.1 of NAR (p8).
CTS: content dependence from no bypass, zero init + real input each step, loss on converged decoded equilibrium — CTS violates all three; trivial ~2-step equilibrium local minimum matches CTS.

### 3. JFB (Wu Fung et al., AAAI 2022)
Method: no_grad solve, one-step graph S(T(u*)) backprop (Fig.3 p5), k=0 Neumann (eq.22). Thm 3.1 descent if T γ-contractive and κ(MᵀM) ≤ 1/γ; Cor 3.1 still descent within ε of u*. Fixed-point iteration tol 1e-4, max 50–200; CIFAR tol 1e-1 for JFB vs 1e-4/500 Jacobian-based. Contraction not enforced; training encouraged contractivity; runtime check never fired (p5, App. E). Input via Q(d) every step.
Results: MNIST 99.4%, SVHN 94.1%, CIFAR 93.7% at 0.84M (≈ MDEQ 10M); vs CG: CIFAR 93.67% vs 87.9%, 146.6 vs 530.9 s/epoch (Table 2); Neumann k=5/10 no gain, slower (Fig.6).
CTS: K=2 unroll from stale z*' is not JFB and breaks its preconditions; JFB re-solves each step, fixed point kept by construction; does not address content use.

### 4. Deep Equilibrium Models (Bai, Kolter, Koltun 2019)
Method: x̃ = x·W_x added to QKV every iteration; z0=0; Broyden fwd √T·1e-5, bwd √T·1e-8, inference √T·1e-2; init N(0,0.05), small operator norm critical (p8); weight norm slows iteration growth; dropout slows convergence; shallow weight-tied warm-up (App. E p15); Thm 2 stacking DEQs adds nothing; Thm 3 any net = weight-tied with input injection.
Results: WT103 24.2 vs Transformer-XL 24.3 PPL, 2.7 vs 8.5 GB; Broyden iterations grow over training, "training pushes the operator norm" (Fig.2 p8–9); too large tolerance diverges perplexity (Fig.3 p9); ε<0.1 or ~30 iterations sufficed.
CTS: residual growth (fact 2) is expected DEQ behaviour that fixed K=2 cannot track; injection is real token encodings, not zero-position summary.

### 5. Implicit Language Models are RNNs (Schöne, Rahmani et al., ICML 2025)
Method: phantom gradient (eq.5) "(s+k)", smoothing λ; z0=0; shared injection MLP into QKV/mixer (p20); curriculum (4+1) for 80% of training then (24+4) Mamba2 / (32+4) Llama, tol 0.05, test cap 4× train cap; implicit model initialized from 80% checkpoint of weight-tied model; transformers need early LR reduction (high spectral norm, p22–23); CatbAbI k=6, λ=0.5, stop 0.03.
Results: 1-layer implicit Mamba2 solves S5, extrapolates 32→128 (Fig.1); ~8 training self-iterations suffice; phantom 4 steps beats full backprop through 16-step unroll (Fig.3 right, Fig.9); 1.3B Llama(32+4) D-Pile PPL 7.24 vs 7.99 (Table 1); (4+1) models reach fixed point organically (rel diff 0.013–0.015, Table 6); simultaneous vs sequential match 97.6–97.7% tokens (path independence).
CTS: recipe at LM scale; K=2 full backprop is the unrolled variant that underperformed; spectral-norm caution for Gemma layers.

### 6. Consistency DEQ (Lin et al., ICML 2026)
Method: fixed z0=0 (unique trajectory); Anderson teacher; intermediate states replaced by endpoint p_aug=0.1; student c_skip/c_out, γ=2, ρ=0.1, Anderson-structured 2-step history, β=0.9; loss λ1 global + (1−λ1) local + λ2 task, EMA target; best λ1=0.8, λ2=0.05.
Results: standard DEQ WT103 PPL 255.9 (1 step), 223.4 (2), 104.3 (8); C-DEQ 47.9, 39.0, 26.4; DEQ ImageNet 1 step 1.17%; local-only consistency gives degenerate one-step solutions (p6); without Anderson structure ~2× steps.
CTS: 1–2 steps far from equilibrium; use fixed z0; distill rather than truncate.

### 7. Lipschitz Multiscale DEQ (Sato & Iiduka, AISTATS 2026)
Method: mean-only GroupNorm with clipped γ, scaled ReLU, conv spectral re-projection ‖W‖≤c; convex-combination residuals (α1=0.5, α2=0.3), softmax fusion; L = product of components (Lemma 3.1, eqs.5–8); backward Lipschitz ≤ forward (Lemma B.8); Anderson max 18 fwd / 20 bwd, threshold 1e-3, Adam 1e-3.
Results (CIFAR-10): MDEQ 93.23% at 17.9 NFEs; L=14.43 93.73%; L=1 91.44% at 5.4; L=0.03 90.47% at 2 (4.75× faster); +JFB 87.3–88.7% (Table 1); "stricter contractive constraints → accuracy deteriorated"; reverting mean-only GN most damaging; removing conv constraint improved accuracy and speed (Table 2); ImageNet same.
CTS: damping only changes speed; lora_A spectral norm does not certify contraction of F; over-contraction trades expressivity for cheap equilibrium.

### 8. Response Renormalization for Critical DEQs (Silva 2026)
Method: adjoint v = Σ(v_iᵀg/σ_i)u_i; CMR lifts critical singular values (σ_i<κ → max(σ_i,m_i)); Phi-CMR m0(1+m0/(σ+m0)); Delta-Phi source gate; matrix-free JVP/VJP + GMRES; finite-horizon adjoint error ≤ ‖(Jᵀ)^N‖ (eqs.25–29 p11); m0=0.03, κ=0.08.
Results: error ratio ≤1.05 vs exact implicit in 65/65 static, 57–59/60 at horizon 7; CMR one-step 0.986 vs JFB 1.011; JFB fastest (Table 2); finite-response error 0.411 (1 step) → 2.5e-4 (64); a mode contributes only with both loss and parameter source; does not repair forward convergence (App. K).
CTS: low–moderate; K=2 truncation error ~0.8 (subagent estimate); modal decomposition as diagnostic.

### 9. Certified Inference and Training for DEQs (Borisevich 2026)
Method: certified input-homotopy continuation (Thm 4.6–4.7), simple folds (Thm 4.14); contraction gives unique equilibrium, ‖x̂−x*‖ ≤ residual/(1−κ) (Prop 4.5); training loaded-Tikhonov test (JJ*+τ²I)w=Δ, weak output direction certified if ‖Δ−Jv‖>‖Δ‖/2; repair via output-preserving dormant rank-one LoRA-like channels; matrix-free CG; §2.2 state Jacobian vs training Jacobian distinct.
Results: small digits prototype; warm-started monotone sweep ends at different equilibrium with near-zero residual (branch error 1.77; p42, Table 2).
CTS: G1 does not imply G2; liftability test applicable; warm-start branch selection concern.

### 10. i-DEQ (Clerc et al. 2026)
Method: inertial z_k = x_k + (1−α)(x_k − x_{k−1}), α=0.2, gradient step on explicit energy f(x,y)+λg_θ(x); restart when k·Σ‖Δx‖²>B²; iterate averaging; JFB; Adam 1e-5; 100 training images; input y every step via data-fidelity gradient; α=0.9 diverges, 0.5 overfits; learning α,τ,λ negligible.
Results: MRI 28.28 dB vs 28.20 (ELDER) vs 27.95 (Anderson); classical DEQ 100 iterations unstable in training, i-DEQ stable; 2–5× faster inference; ELDER fails on Rician noise, i-DEQ +4.13 dB.
CTS: under-solving destabilizes training; inertia/Anderson helps; explicit data term forces input dependence (speculative analogy).

Evidence labels: STRONG — lazy-collapse signature match; under-iteration harmful; damping doesn't move fixed point. MODERATE — bypass as cause of starvation (analogy); injection quality; JFB/phantom recipe; warm-start branch issue. SPECULATIVE — masking bypass creates content use; energy/data-term design; liftability/modal diagnostics; subagent numeric extrapolations.
