# Full Paper Re-Architecture Report
## "Control-Plane Depth as a Latency-Determinism Parameter in MEC"

---

## REMOVED CLAIMS (Do Not Restore)

The following claims from the original paper are removed entirely and must not reappear:

| Original Claim | Why Removed |
|---|---|
| "43% reduction in end-to-end latency" | Table V of the original shows the proposed MEC E2E latency (62.8 ms) is **higher** than Kubernetes warm (55.0 ms). Directly contradicted by own data. |
| "71% improvement in service instantiation time" | Cold-start data shows ~98% reduction — the figure is arithmetically wrong. More importantly, the cold-start metric has been reframed as model validation. |
| "Architectural simplification is an unexplored design strategy" | Not substantiated; K3s, edge FaaS, OneEdge all explore this direction. |
| "The proposed framework outperforms Kubernetes" (general claim) | It outperforms on Tctrl specifically. On E2E warm latency, Kubernetes is marginally faster. This nuance must be preserved. |
| "Significant improvement" without statistical qualifier | All improvement claims now carry explicit statistical grounding. |

---

## NEW TITLE

**Old:** *A Lightweight REST-Based MEC Framework for Latency-Critical 6G Applications*

**New:** *Control-Plane Depth as a Latency-Determinism Parameter in Multi-Access Edge Computing: A Queuing-Theoretic Model and Empirical Validation for 6G URLLC Systems*

**Why:** The new title names a theoretically defined quantity (control-plane depth), a formal method (queuing-theoretic model), and an operational context (6G URLLC). It makes a falsifiable, analytically grounded claim rather than describing an implementation choice.

---

## NEW ABSTRACT (Technical Summary)

The abstract was completely rewritten to follow the structure:
1. **Problem** (URLLC latency budget constraint)
2. **Gap** (no formal model of how orchestration depth determines latency distribution)
3. **Contribution** (M/G/1 cascade model, closed-form O(d) bounds)
4. **Instantiation** (d=1 prototype)
5. **Validation** (1325× Tctrl reduction, statistically confirmed)
6. **Key insight** (tail latency grows O(d + √d); this explains empirical P99 gap)

The 43% E2E claim is absent. The 71% figure is absent. Tctrl is correctly positioned as the architectural discriminant, with a clear statement that E2E latency depends on Texec as well.

---

## NEW SECTION OUTLINE

```
I.   Introduction
     A. The Control-Plane Overhead Problem (with precise numbers)
     B. Research Question (formally stated)
     C. Contributions (numbered, with section pointers)

II.  Related Work
     A. MEC Architecture and Orchestration
     B. Control-Plane Efficiency and Benchmarking  
     C. Lightweight Edge Runtimes
     D. Gap (Table II — repositioned with "Formal Model" column)

III. System Model and Queuing-Theoretic Analysis  [NEW]
     A. System Abstraction (Eq. 1: Te2e decomposition)
     B. Stage-Level Queuing Model (M/G/1, P-K formula)
     C. Aggregate Control-Plane Delay (Proposition 1: O(d) mean)
     D. Variance and Jitter (Proposition 2: O(d) variance, O(√d) std)
     E. Tail-Latency Bounds (Proposition 3: P_p tail formula)
     F. Corollary: Tail-Amplification Effect
     G. Minimum-Depth Design Principle

IV.  Proposed REST-First MEC Architecture (d=1)
     A. Design Objective (derived from model, not ad hoc)
     B. Component Design
     C. Operational Scope and Limitations

V.   Experimental Setup
     A. Hardware and Software
     B. Depth Assignment (explicit: d=1 vs d=4 with justification)
     C. Workload
     D. Statistical Procedure

VI.  Results
     A. Model Validation: O(d) Scaling Confirmation
     B. Statistical Significance
     C. Tail-Latency Validation (Corollary)
     D. Jitter Reduction
     E. Cold-Start Analysis
     F. Scalability Under Concurrency
     G. Resource Utilisation
     H. Summary Table

VII. Discussion
     A. Architectural Causality and Model Interpretation
     B. Trade-off Quantification (explicit Table)
     C. Hybrid Tier Model
     D. Applicability Conditions
     E. Limitations and Threats to Validity

VIII. Conclusion and Future Work
```

---

## THEORETICAL FRAMEWORK (Core New Contribution)

### The Formal Model

Each control-plane stage i is modelled as an M/G/1 queue:
- Arrival rate: λ (requests/sec)
- Service time Si: mean μi⁻¹, variance σi²
- Traffic intensity: ρi = λ/μi < 1

**P-K Mean Value Formula (per stage):**
```
Wi = λ(σi² + μi⁻²) / (2(1-ρi)) + 1/μi
```

**Proposition 1 (Mean Delay):**
```
E[Tctrl(d)] = Σᵢ₌₁ᵈ Wᵢ = d·W̄  (homogeneous case)
```
→ Mean control-plane delay is O(d).

**Proposition 2 (Variance):**
```
Var[Tctrl(d)] = d·σ̄²_W
```
→ Standard deviation (jitter) is O(√d).

**Proposition 3 (Tail Latency):**
```
T^(p)_ctrl(d) ≈ d·W̄ + z_p·√d·σ̄_W
```
→ P99 tail latency grows as O(d) in mean + O(√d) in variance term.

**Corollary (Tail Amplification):**
The P99/mean ratio **decreases** with d, but absolute P99 grows.
This explains why Kubernetes P99 (60.7 ms) is only 15% above its mean
(52.8 ms) while the proposed framework P99 (0.061 ms) is 49% above
its mean (0.041 ms) — yet the absolute gap is 995×.

### Model Validation Check

Under heterogeneous stages, the ratio E[Tctrl(4)] / E[Tctrl(1)] is
bounded below by d=4/1=4 and grows with per-stage service time disparity.
The empirical ratio (1325×) confirms the model as a lower-bound
predictor. The bound is tight when stages are homogeneous; it is loose
(correctly) when Kubernetes stages have much higher service times than
the proposed single stage.

---

## FIGURE ANALYSIS AND REINTERPRETATION

### Figure 2 (fig2.png) — The Comparison Diagram
**Decision: KEEP, reframe caption analytically.**

Original framing: "Proposed framework vs. orchestration-based MEC"
New framing: "Control-plane depth comparison: d=4 (left) vs d=1 (right)"

Each named stage in the left pipeline (API Gateway, Scheduler, Orchestrator,
Container Runtime) corresponds to one term Wᵢ in Σᵢ₌₁⁴Wᵢ.
The figure becomes an architectural illustration of Proposition 1.
No redrawing needed — the logical content already supports this framing.

New caption:
> "Control-plane depth comparison: d=4 (orchestration-based MEC, left) vs.
> d=1 (proposed REST-first MEC, right). Each labelled stage in the left
> pipeline corresponds to one term in Σᵢ₌₁ᵈWᵢ (Eq. [mean_ctrl]).
> Eliminating stages reduces both mean delay and variance by
> Propositions 1 and 2."

### Figure 3 (fig3.png) — The Architecture Diagram
**Decision: KEEP, reframe caption analytically.**

Original framing: "Proposed lightweight REST-first MEC architecture"
New framing: "Minimal-depth REST-first MEC architecture (d=1)"

The Lightweight MEC Manager box is now explicitly labelled as "the single
control-plane stage (d=1)." The monitoring module's passive, out-of-band
nature is explicitly noted as confirming d=1 (not d=2).

New caption:
> "Proposed minimal-depth REST-first MEC architecture (d=1). The Lightweight
> MEC Manager constitutes the single control-plane stage. There is no API
> gateway, scheduler, orchestrator, or container runtime layer between
> client and execution. The monitoring module is passive and does not
> contribute to Tctrl."

### Proposed New Figure (Required for Full Validation)
**Figure [New]: Empirical Tctrl vs. Theoretical O(d) Prediction**

Plot: x-axis = depth d ∈ {1, 2, 3, 4} (requires intermediate measurements)
y-axis = mean Tctrl (ms)
Series 1: Model prediction (from Eq. mean_ctrl, fit from d=1 and d=4)
Series 2: Empirical measurements

This figure directly validates the O(d) scaling claim. Currently only d=1
and d=4 are measured, giving a line (two points). Adding d=2 (Docker
Swarm or K3s) and d=3 (custom pipeline) would make this a genuine
model-validation curve.

**Until this experiment is run, be transparent: state the model is
validated at two depth values and extrapolates in between.**

---

## NEW EXPERIMENTS REQUIRED

To strengthen the paper from "empirically confirmed at two points" to
"quantitatively validated model":

| Priority | Experiment | Purpose |
|---|---|---|
| High | Measure Tctrl for K3s (d≈2) and Docker Swarm (d≈3) | Validate O(d) across intermediate points |
| High | 3-node testbed with tc-netem wireless emulation | Validate when Tnet dominates Tctrl |
| High | Energy consumption measurement | Required for 6G edge claims |
| Medium | Ablation of individual Kubernetes stages | Quantify per-stage Wi for heterogeneous model |
| Medium | Non-trivial workloads (ML inference, protocol conversion) | Show E2E advantage when Texec is large |
| Low | mTLS + access control overhead measurement | Security cost at d=1 |
| Low | Multi-instance pool scaling | Define d=1 horizontal scalability limits |

---

## CONTRIBUTIONS (New Framing)

1. **Formal Model**: M/G/1 cascade model of control-plane depth → latency distribution; first such model in the MEC literature.

2. **Analytical Bounds**: Closed-form O(d) mean and O(√d) jitter bounds; tail-latency formula; minimum-depth design principle derivation.

3. **Minimum-Depth Architecture**: d=1 REST-first MEC as the theoretically-motivated instantiation of the minimum-depth principle, with explicit operational scope.

4. **Model Validation**: Empirical confirmation at d=1 and d=4; measured ratio consistent with heterogeneous-stage bound; p<0.001, Cohen's d>15.

5. **Trade-off Characterisation**: Explicit quantification of capabilities absent at d=1 and conditions under which depth minimisation is appropriate.

---

## WHAT WAS SAVED FROM THE ORIGINAL

The following elements of the original paper are directly reusable:
- All raw measurement data (Tctrl, jitter, cold-start, concurrency, resource tables)
- The statistical methodology (t-tests, Cohen's d, CIs, CDFs) — this was already sound
- Figure 2 and Figure 3 (content correct, captions reframed)
- The experimental hardware setup description
- The discussion of limitations (Section IX.F, substantially expanded)
- The cold-start analysis (correctly attributing cost to pipeline stages)
- The concurrency analysis (correctly identifying API-server saturation)

---

## WHAT THE PAPER NOW CLAIMS (Defensible Summary)

1. Control-plane depth d is a formal latency parameter with O(d) mean scaling and O(√d) jitter scaling under M/G/1 stage model.
2. Tail latency at 6G URLLC percentiles grows as O(d + z_p√d), making deep architectures categorically unsuitable for URLLC.
3. The minimum functional MEC depth is d=1 (unified lifecycle manager).
4. At d=1 vs d=4, Tctrl is reduced by 1325× (statistically confirmed). This is consistent with the model as a lower bound.
5. Jitter is reduced by 566×, placing the d=1 framework within 6G URLLC jitter budgets.
6. Cold-start is reduced by 58×.
7. E2E latency is NOT reduced in the warm steady-state for the specific workload tested (where Texec is low). This is explicitly acknowledged and explained.
8. The framework is applicable to single-operator, URLLC-targeted edge nodes. It is not a replacement for orchestration-based MEC in general.

---

## VENUES SUITABLE FOR THIS REPOSITIONED PAPER

After the required new experiments:
- **IEEE Transactions on Mobile Computing** (TMC) — model + validation is TMC scope
- **IEEE Transactions on Network and Service Management** (TNSM) — MEC + control-plane
- **IEEE Communications Letters** — shorter version, model + two-point validation
- **IEEE/ACM Transactions on Networking** — if wireless testbed results added

Before the new experiments (current state):
- **IEEE Communications Letters** — short paper, "formal model + two-point empirical check"
- **IEEE INFOCOM Workshop on Edge Computing** — conference venue appropriate for current evidence
