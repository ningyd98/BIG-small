# G3 independent optical reference repair plan

2026-12-01 · gpt-6.2-astra · Development only

## Problem

P truth/reference_failure contains ValueError: independent optical capture did not match the retained source. reference is null and offline_pixels_sha256 empty. Blind input and seal exist. Original admitted dispatch at step 120; VISUAL_SERVO_REJECTED at 856, marker geometry unavailable. Neither that known outcome nor exit 0 adjudicates the optical predicate.

## Hypothesis

Ordinary handoff uses dynamic_vision.capture → capture_sensor_frame → _capture_cached_observed → camera._capture. Independent capture_sensor_frame_with_instances uses the same backend._rng after ordinary acquisition. backend.py:1010 reads camera_depth_noise_m (default 0.001); camera.py:218–222 consumes rng.normal when positive. Exact independently redrawn noisy depth is unlikely to match; consumed live RNG may also affect later frames. observations.py:299–322 transports f32 little-endian bytes. Existing compound error cannot identify which predicate(s) failed in P.

## Scope

Append new development observer, probe, pure equality tests and receipts in this round only, separately named cache raw. Preserve original source, collector, P seal and blind input, N allocation, population, gate and physical scoring. Reuse original collector via narrowly scoped subclass at handoff, original scorer/readers. No changed controller or simulation runtime.

## Prerequisites

Verify all pinned hashes, P seal and packet identities, both original allocations and N destination absent. Exact exported runtime tree, original module origin checks at startup and after, EGL renderer lock, ordinary environment / Python ABI and assets as anchored preflight; no paid calls, no real motion. Private exclusive-create raw. Record actual effective noise, generator class/state digest and camera mode. No secret-bearing exports.

## Execution and decision gates

1. Before simulation, test independent per-predicate diagnostics with injected mismatches (each channel, state, identity, calibration, cache, dimension and RNG); confirm any single mismatch blocks publication. Unit test clone independence and unchanged actual source generator after reference, positive noise and no tolerance. Confirm ordinary blind packet excludes all diagnostic fields.

2. One separately identified stationary supplemental diagnostic reset outside assigned/, same registered t01-nominal handoff setup, no candidate, dispatch or command. Instrument only handoff, halt before stage/dispatch; record physics step, episode, command delta, RNG fingerprints, import identities. If expected no-command setup cannot be preserved stop. This one reset is recorded solely as preflight; it cannot enter any opportunity or placement count.

3. Immediately before unmodified ordinary handoff capture clone live Generator twice by deep copy; verify distinct instances, identical complete bit-generator state and bit-generator class. Retain native source observation and ordinary post-capture generator digest. Characterize legacy next-draw with an isolated clone of ordinary post-state at held tick (never advance live RNG). Capture independent RGB/depth/instances using original camera.capture_with_instances and exact effective scene/episode/noise/data but pre-source cloned RNG. No reseeding, live-state rewind, noise change, mock pixels, copied depth or injected source labels. Enforce actual clone post-state equals ordinary post-state. Restrict extra legacy diagnostic render to supplemental only.

4. Report every original compound predicate separately plus shape, RGB mode, lengths, scene, episode, time, physics tick, cache object identity, all 3 offline pass digests, before/after physics and RNG/cache unchanged. Record source/reference channel SHA/lengths and mismatch counts, raw source and reference kept distinct. Require exact bytes for decoded RGB, little-endian f32 depth and mask, strict registered handoff ID/binding link, instance geometry labels and shape, raw seals. Prove live capture untouched, no observer data to online control. Rerendering costs wall time; preserve real clocks and TTL.

5. Only on successful supplemental replay, preserved predicates, clean preflight and original N still unused: run preassigned N once with corrected observer, no legacy extra render, authentic post-expiry handling and fixed original TTL. Recheck independently in N, seal failures verbatim, never retry. Otherwise retain N unused and stop. Unexpected different root or expanded scope requires new Astra plan. Read original P blind independently; P truth UNKNOWN even if supplemental matches. Preserve original cross-tree and join requirements, explicit exclusions, and count only actually qualified episodes.

## Acceptance

Software RED/GREEN, supplemental stationary parity, actual N and formal acceptance are four separate statuses. P physical eligibility remains UNKNOWN; no accepted positive claim, retrospective RNG causal claim, replacement, or denominator credit. Underlying marker stop remains separately observed. Any new formal validation or positive opportunity requires distinct future authorization. Preserve failures, step/phase reports and normal verified Git delivery.

Input paths and exact SHA256 values are recorded in plan.json.
