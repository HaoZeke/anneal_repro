//! Public-path board for one Lennard-Jones seed.
//!
//! `lj_board <n> <derived|recommended> <seed> <budget>`
//!
//! Calls `cluster_search::search`, so the preset's two-phase surface is the
//! relaxation a user gets. One `StdRng` lives inside that entry. The ledger
//! stops at the deposited minimum plus 0.001. A hit's charged count is the
//! calls to the stop. A miss runs to the budget.
//!
//! This file is a scoring harness. It is not part of the library.

use anneal_core::csm;
use anneal_core::methods::cluster_hopping::{Config, Ledger, random_cluster};
use anneal_core::methods::cluster_search;
use anneal_core::potentials::PairPotential;
use ndarray::{Array1, ArrayView1};
use rand::SeedableRng;
use std::time::Instant;

const TOLERANCE: f64 = 0.001;

fn reference_for(n: usize) -> f64 {
    match n {
        38 => -173.928427,
        55 => -279.248470,
        75 => -397.492331,
        98 => -543.665361,
        150 => -893.310258,
        _ => {
            eprintln!("no deposited reference for n={n}");
            std::process::exit(2);
        }
    }
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.first().map(String::as_str) == Some("bench") {
        bench_propose();
        return;
    }
    if args.first().map(String::as_str) == Some("profile") {
        if args.get(1).map(String::as_str) == Some("propose") {
            profile_propose_only();
            return;
        }
        if args.get(1).map(String::as_str) == Some("search") {
            profile_search_only();
            return;
        }
        if args.get(1).map(String::as_str) == Some("sym") {
            profile_sym();
            return;
        }
        if args.get(1).map(String::as_str) == Some("gtol") {
            profile_gtol();
            return;
        }
        profile();
        return;
    }
    if args.first().map(String::as_str) == Some("start") && args.len() == 3 {
        let n: usize = args[1].parse().expect("n");
        let seed: u64 = args[2].parse().expect("seed");
        let cfg = Config::recommended(n);
        let mut rng = rand::rngs::StdRng::seed_from_u64(seed);
        let start = random_cluster(n, 0.7, cfg.min_separation, &mut rng);
        for i in 0..n {
            println!(
                "{:.16} {:.16} {:.16}",
                start[3 * i],
                start[3 * i + 1],
                start[3 * i + 2]
            );
        }
        return;
    }
    if args.first().map(String::as_str) == Some("from") && args.len() == 6 {
        let n: usize = args[1].parse().expect("n");
        let arm = args[2].as_str();
        let seed: u64 = args[3].parse().expect("seed");
        let budget: usize = args[4].parse().expect("budget");
        let coords = std::fs::read_to_string(&args[5]).expect("coords");
        let flat: Vec<f64> = coords
            .split_whitespace()
            .map(|word| word.parse().expect("coord"))
            .collect();
        if flat.len() != 3 * n {
            eprintln!("expected {} coordinates, got {}", 3 * n, flat.len());
            std::process::exit(2);
        }
        let start = Array1::from(flat);
        run_search(n, arm, seed, budget, Some(start.view()));
        return;
    }
    if args.len() != 4 {
        eprintln!("usage: lj_board <n> <derived|recommended> <seed> <budget>");
        std::process::exit(2);
    }
    let n: usize = args[0].parse().expect("n");
    let arm = args[1].as_str();
    let seed: u64 = args[2].parse().expect("seed");
    let budget: usize = args[3].parse().expect("budget");
    run_search(n, arm, seed, budget, None);
}

fn run_search(n: usize, arm: &str, seed: u64, budget: usize, start: Option<ArrayView1<f64>>) {
    let reference = reference_for(n);
    let cfg = match arm {
        "derived" => Config::derived(n),
        "recommended" => Config::recommended(n),
        _ => {
            eprintln!("arm must be derived or recommended");
            std::process::exit(2);
        }
    };
    let digest = cfg.resolved_sha256().expect("config digest");
    let potential = PairPotential::lennard_jones(n);
    let mut ledger = Ledger::new(budget);
    ledger.stop_below(reference + TOLERANCE);
    let started = Instant::now();
    let searched = match start {
        Some(geometry) => {
            cluster_search::search_from(&potential, &cfg, &mut ledger, geometry, seed)
        }
        None => cluster_search::search(&potential, &cfg, &mut ledger, seed),
    };
    let (outcome, _stats) = searched.unwrap_or_else(|error| {
        eprintln!("search failed: {error}");
        std::process::exit(1);
    });
    let wall = started.elapsed().as_secs_f64();
    let hit = outcome.best <= reference + TOLERANCE;
    let force_to_hit = if hit {
        outcome.charged.to_string()
    } else {
        String::new()
    };
    println!(
        "{seed},{n},{arm},{budget},{:.6},{},{},{force_to_hit},{wall:.6},{digest},{reference:.6},{TOLERANCE},cluster_search",
        outcome.best,
        if hit { 1 } else { 0 },
        outcome.charged,
    );
}

fn profile_propose_only() {
    use rand::SeedableRng;
    use rand::rngs::StdRng;
    for n in [38usize, 75, 98, 150] {
        let mut rng = StdRng::seed_from_u64(2000);
        let x = random_cluster(n, 0.7, 0.85, &mut rng);
        let classes = vec![0u32; n];
        let started = Instant::now();
        let projection = csm::propose(x.view(), &classes);
        let wall = started.elapsed().as_secs_f64();
        eprintln!(
            "n={n} propose={wall:.4}s measure={:.4}",
            projection.map(|p| p.measure).unwrap_or(f64::NAN)
        );
    }
}

fn profile_gtol() {
    use rand::SeedableRng;
    use rand::rngs::StdRng;
    use rgmin::{GradNorm, Lbfgs};
    for n in [38usize, 75, 98, 150] {
        let potential = PairPotential::lennard_jones(n);
        let mut rng = StdRng::seed_from_u64(19);
        let x = random_cluster(n, 0.7, 0.85, &mut rng);
        let mut cold = Lbfgs::default();
        cold.gtol = 1.0e-3;
        cold.norm = GradNorm::Infinity;
        let (f0, x0, evals0) =
            cold.minimize(x.view(), 400, |v| Some(potential.value_and_gradient(v)));
        let mut total_tight = 0usize;
        let mut total_sloppy = 0usize;
        let mut runs = 0usize;
        for step in 0..8 {
            let mut y = x0.clone();
            for (k, value) in y.iter_mut().enumerate() {
                *value += 0.15 * (((k + step * 17) % 5) as f64 - 2.0);
            }
            let mut tight = Lbfgs::default();
            tight.gtol = 1.0e-3;
            tight.norm = GradNorm::Infinity;
            let (_, xt, et) =
                tight.minimize(y.view(), 400, |v| Some(potential.value_and_gradient(v)));
            let mut sloppy = Lbfgs::default();
            sloppy.norm = GradNorm::Euclidean;
            sloppy.gtol = 0.007 * (3.0 * n as f64).sqrt();
            let (_, xs, es) =
                sloppy.minimize(y.view(), 400, |v| Some(potential.value_and_gradient(v)));
            let gt = eindir_core::gradient::Gradient::grad(&potential, xt.view());
            let gs = eindir_core::gradient::Gradient::grad(&potential, xs.view());
            let rms = |g: &ndarray::Array1<f64>| {
                (g.iter().map(|v| v * v).sum::<f64>() / (3.0 * n as f64)).sqrt()
            };
            eprintln!(
                "n={n} step={step} tight_evals={et} sloppy_evals={es} tight_f={:.4} sloppy_f={:.4} tight_rms={:.3e} sloppy_rms={:.3e}",
                potential.value_and_gradient(xt.view()).0,
                potential.value_and_gradient(xs.view()).0,
                rms(&gt),
                rms(&gs)
            );
            total_tight += et;
            total_sloppy += es;
            runs += 1;
        }
        eprintln!(
            "n={n} cold_evals={evals0} cold_f={f0:.3} mean_tight={:.1} mean_sloppy={:.1}",
            total_tight as f64 / runs as f64,
            total_sloppy as f64 / runs as f64
        );
    }
}

fn profile_search_only() {
    use anneal_core::bias::{BasinIndex, EuclideanMetric, Fingerprint, SortedPairs};
    use rand::SeedableRng;
    use rand::rngs::StdRng;
    for n in [75usize, 98, 150] {
        let mut rng = StdRng::seed_from_u64(3);
        let x = random_cluster(n, 0.7, 0.85, &mut rng);
        let reps = 50;
        let started = Instant::now();
        let mut acc = 0usize;
        for _ in 0..reps {
            acc += anneal_core::structure::cna(x.view(), n, 1.35).bonds;
        }
        let cna_ms = started.elapsed().as_secs_f64() * 1000.0 / reps as f64;
        let spec = SortedPairs { n_points: n };
        let started = Instant::now();
        let mut sink = 0.0;
        for _ in 0..reps {
            sink += spec.describe(x.view())[0];
        }
        let desc_ms = started.elapsed().as_secs_f64() * 1000.0 / reps as f64;
        let mut index = BasinIndex::new(spec, 0.7).with_metric(Box::new(EuclideanMetric));
        for i in 0..200 {
            let mut y = x.clone();
            y[0] += 0.01 * i as f64;
            index.basin_of(y.view());
        }
        let started = Instant::now();
        let mut hit = 0usize;
        for _ in 0..20 {
            hit += index.basin_of(x.view());
        }
        let revisit_ms = started.elapsed().as_secs_f64() * 1000.0 / 20.0;
        let mut z = x.clone();
        z[1] += 3.0;
        let started = Instant::now();
        for _ in 0..20 {
            hit += index.basin_of(z.view());
        }
        let miss_ms = started.elapsed().as_secs_f64() * 1000.0 / 20.0;
        let spec_soap = anneal_core::soap::SoapSpec {
            n_max: 3,
            l_max: 6,
            rcut_nn: 3.5,
        };
        let soap_reps = 10;
        let started = Instant::now();
        for _ in 0..soap_reps {
            sink += anneal_core::soap::local_spectra(x.view(), spec_soap)[[0, 0]];
        }
        let spectra_ms = started.elapsed().as_secs_f64() * 1000.0 / soap_reps as f64;
        let started = Instant::now();
        for _ in 0..soap_reps {
            sink += anneal_core::soap::step_away_fivefold(x.view(), 0.35, &mut rng)[0];
        }
        let five_ms = started.elapsed().as_secs_f64() * 1000.0 / soap_reps as f64;
        let started = Instant::now();
        for _ in 0..soap_reps {
            sink += anneal_core::soap::step_away_fivefold_measured(x.view(), 0.35)[0];
        }
        let measured_ms = started.elapsed().as_secs_f64() * 1000.0 / soap_reps as f64;
        eprintln!(
            "n={n} cna_ms={cna_ms:.4} describe_ms={desc_ms:.4} revisit_ms={revisit_ms:.4} miss_ms={miss_ms:.4} spectra_ms={spectra_ms:.4} five_ms={five_ms:.4} measured_ms={measured_ms:.4} acc={acc} sink={sink:.3} hit={hit}"
        );
    }
    use eindir_core::gradient::Gradient;
    use ndarray::Array1;
    use std::sync::atomic::{AtomicU64, Ordering};
    struct Probe {
        inner: PairPotential,
        fg_ns: AtomicU64,
        calls: AtomicU64,
    }
    impl eindir_core::Objective<f64> for Probe {
        fn dim(&self) -> usize {
            eindir_core::Objective::dim(&self.inner)
        }
        fn bounds(&self) -> &eindir_core::bounds::Bounds<f64> {
            self.inner.bounds()
        }
        fn eval(&self, x: ndarray::ArrayView1<f64>) -> f64 {
            eindir_core::gradient::DifferentiableObjective::value_and_gradient(self, x).0
        }
    }
    impl Gradient<f64> for Probe {
        fn grad(&self, x: ndarray::ArrayView1<f64>) -> Array1<f64> {
            eindir_core::gradient::DifferentiableObjective::value_and_gradient(self, x).1
        }
        fn dim(&self) -> usize {
            eindir_core::Objective::dim(&self.inner)
        }
    }
    impl eindir_core::gradient::DifferentiableObjective<f64> for Probe {
        fn value_and_gradient(&self, x: ndarray::ArrayView1<f64>) -> (f64, Array1<f64>) {
            let started = Instant::now();
            let out = self.inner.value_and_gradient(x);
            self.fg_ns
                .fetch_add(started.elapsed().as_nanos() as u64, Ordering::Relaxed);
            self.calls.fetch_add(1, Ordering::Relaxed);
            out
        }
    }
    for (n, budget) in [(98usize, 40_000usize), (150, 20_000)] {
        let cfg = Config::recommended(n);
        let probe = Probe {
            inner: PairPotential::lennard_jones(n),
            fg_ns: AtomicU64::new(0),
            calls: AtomicU64::new(0),
        };
        let mut ledger = Ledger::new(budget);
        let started = Instant::now();
        let (outcome, _) = cluster_search::search(&probe, &cfg, &mut ledger, 2000).expect("search");
        let wall = started.elapsed().as_secs_f64();
        let calls = probe.calls.load(Ordering::Relaxed).max(1);
        let fg = probe.fg_ns.load(Ordering::Relaxed) as f64 / 1e9;
        eprintln!(
            "n={n} budget={budget} charged={} calls={calls} wall={wall:.3}s ms/call={:.4} fg_ms={:.4} overhead_ms={:.4} best={:.3}",
            outcome.charged,
            wall * 1000.0 / calls as f64,
            fg * 1000.0 / calls as f64,
            (wall - fg) * 1000.0 / calls as f64,
            outcome.best
        );
    }
}

fn profile_sym() {
    use anneal_core::symmetrise::{detect_all, orbit_complete_core};
    use rand::SeedableRng;
    use rand::rngs::StdRng;
    for n in [38usize, 75, 98, 150] {
        let mut rng = StdRng::seed_from_u64(3);
        let x = random_cluster(n, 0.7, 0.85, &mut rng);
        let reps = 20;
        let started = Instant::now();
        let mut kept = 0usize;
        for _ in 0..reps {
            kept += detect_all(x.view(), n, &[2, 3, 4, 5, 6], 0.5).len();
        }
        let detect_ms = started.elapsed().as_secs_f64() * 1000.0 / reps as f64;
        let started = Instant::now();
        let mut orbits = 0usize;
        for _ in 0..reps {
            if orbit_complete_core(x.view(), n, 0.5, 0.4, 0.6, 0.4).is_some() {
                orbits += 1;
            }
        }
        let orbit_ms = started.elapsed().as_secs_f64() * 1000.0 / reps as f64;
        let started = Instant::now();
        let mut proposed = 0usize;
        let classes = vec![0u32; n];
        for _ in 0..reps {
            if csm::propose(x.view(), &classes).is_some() {
                proposed += 1;
            }
        }
        let propose_ms = started.elapsed().as_secs_f64() * 1000.0 / reps as f64;
        eprintln!(
            "n={n} detect_ms={detect_ms:.3} orbit_ms={orbit_ms:.3} propose_ms={propose_ms:.3} kept={kept} orbits={orbits} proposed={proposed}"
        );
    }
}

fn profile() {
    use anneal_core::assignment::minimum_cost_assignment;
    use anneal_core::methods::warm_lbfgs::WarmLbfgs;
    use eindir_core::gradient::Gradient;
    use ndarray::Array1;
    use rand::SeedableRng;
    use rand::rngs::StdRng;
    use rgmin::{GradNorm, Lbfgs};
    use std::sync::atomic::{AtomicU64, Ordering};

    let sizes = [38usize, 55, 75, 98, 150];
    eprintln!("kernel");
    for n in sizes {
        let potential = PairPotential::lennard_jones(n);
        let mut rng = StdRng::seed_from_u64(7);
        let x = random_cluster(n, 0.7, 0.85, &mut rng);
        let mut sink = 0.0;
        let warmup = 20;
        for _ in 0..warmup {
            let (e, g) = potential.value_and_gradient(x.view());
            sink += e + g[0];
        }
        let reps = 200;
        let started = Instant::now();
        for _ in 0..reps {
            let (e, g) = potential.value_and_gradient(x.view());
            sink += e + g[0];
        }
        let alloc_ms = started.elapsed().as_secs_f64() * 1000.0 / reps as f64;
        let mut gbuf = vec![0.0; 3 * n];
        for _ in 0..warmup {
            sink += lj_into(x.as_slice().unwrap(), n, &mut gbuf);
        }
        let started = Instant::now();
        for _ in 0..reps {
            sink += lj_into(x.as_slice().unwrap(), n, &mut gbuf);
        }
        let bare_ms = started.elapsed().as_secs_f64() * 1000.0 / reps as f64;
        eprintln!("n={n} alloc_ms={alloc_ms:.5} bare_ms={bare_ms:.5} sink={sink:.3}");
    }

    eprintln!("quench");
    for n in sizes {
        let potential = PairPotential::lennard_jones(n);
        let mut rng = StdRng::seed_from_u64(11);
        let x = random_cluster(n, 0.7, 0.85, &mut rng);
        for (label, norm, tol) in [
            ("inf-1e-3", GradNorm::Infinity, 1.0e-3),
            ("rms-0.007", GradNorm::Infinity, 0.007),
            (
                "eucl-rms-0.007",
                GradNorm::Euclidean,
                0.007 * (3.0 * n as f64).sqrt(),
            ),
        ] {
            let mut opt = Lbfgs::default();
            opt.gtol = tol;
            opt.norm = norm;
            opt.max_line_evals = 20;
            let mut calls = 0usize;
            let started = Instant::now();
            let (f, xr, evals) = opt.minimize(x.view(), 200, |v| {
                calls += 1;
                Some(potential.value_and_gradient(v))
            });
            let wall = started.elapsed().as_secs_f64();
            let g = Gradient::grad(&potential, xr.view());
            let inf = g.iter().fold(0.0_f64, |m, v| m.max(v.abs()));
            let rms = (g.iter().map(|v| v * v).sum::<f64>() / (3.0 * n as f64)).sqrt();
            eprintln!(
                "n={n} {label} evals={evals} calls={calls} wall={wall:.4}s ms/call={:.4} f={f:.4} inf={inf:.3e} rms={rms:.3e}",
                wall * 1000.0 / calls.max(1) as f64
            );
        }
        let mut warm = WarmLbfgs::default();
        warm.gtol = 1.0e-3;
        let mut calls = 0usize;
        let started = Instant::now();
        let (f, _, evals) = warm.minimize(x.view(), 200, |v| {
            calls += 1;
            Some(potential.value_and_gradient(v))
        });
        let wall = started.elapsed().as_secs_f64();
        eprintln!(
            "n={n} warm-inf-1e-3 evals={evals} calls={calls} wall={wall:.4}s ms/call={:.4} f={f:.4}",
            wall * 1000.0 / calls.max(1) as f64
        );
    }

    eprintln!("propose");
    for n in sizes {
        let mut rng = StdRng::seed_from_u64(2000);
        let x = random_cluster(n, 0.7, 0.85, &mut rng);
        let classes = vec![0u32; n];
        let started = Instant::now();
        let projection = csm::propose(x.view(), &classes);
        let wall = started.elapsed().as_secs_f64();
        let measure = projection.as_ref().map(|p| p.measure).unwrap_or(f64::NAN);
        eprintln!("n={n} propose={wall:.4}s measure={measure:.4}");
    }

    eprintln!("hungarian");
    for n in [38usize, 75, 98, 150] {
        let mut costs = vec![0.0; n * n];
        for (i, slot) in costs.iter_mut().enumerate() {
            *slot = ((i * 17) % 97) as f64 * 0.01;
        }
        let started = Instant::now();
        let reps = 5;
        for _ in 0..reps {
            let _ = minimum_cost_assignment(&costs, n);
        }
        let wall = started.elapsed().as_secs_f64() / reps as f64;
        eprintln!("n={n} hungarian={wall:.4}s");
    }

    eprintln!("search");
    struct Probe {
        inner: PairPotential,
        fg_ns: AtomicU64,
        calls: AtomicU64,
    }
    impl eindir_core::Objective<f64> for Probe {
        fn dim(&self) -> usize {
            eindir_core::Objective::dim(&self.inner)
        }
        fn bounds(&self) -> &eindir_core::bounds::Bounds<f64> {
            self.inner.bounds()
        }
        fn eval(&self, x: ndarray::ArrayView1<f64>) -> f64 {
            eindir_core::gradient::DifferentiableObjective::value_and_gradient(self, x).0
        }
    }
    impl eindir_core::gradient::Gradient<f64> for Probe {
        fn grad(&self, x: ndarray::ArrayView1<f64>) -> Array1<f64> {
            eindir_core::gradient::DifferentiableObjective::value_and_gradient(self, x).1
        }
        fn dim(&self) -> usize {
            eindir_core::Objective::dim(&self.inner)
        }
    }
    impl eindir_core::gradient::DifferentiableObjective<f64> for Probe {
        fn value_and_gradient(&self, x: ndarray::ArrayView1<f64>) -> (f64, Array1<f64>) {
            let started = Instant::now();
            let out = self.inner.value_and_gradient(x);
            self.fg_ns
                .fetch_add(started.elapsed().as_nanos() as u64, Ordering::Relaxed);
            self.calls.fetch_add(1, Ordering::Relaxed);
            out
        }
    }
    for n in [38usize, 75, 98, 150] {
        for arm in ["recommended", "derived"] {
            let cfg = match arm {
                "derived" => Config::derived(n),
                _ => Config::recommended(n),
            };
            let probe = Probe {
                inner: PairPotential::lennard_jones(n),
                fg_ns: AtomicU64::new(0),
                calls: AtomicU64::new(0),
            };
            let budget = if n >= 98 { 8_000 } else { 4_000 };
            let mut ledger = Ledger::new(budget);
            let started = Instant::now();
            let (outcome, _) =
                cluster_search::search(&probe, &cfg, &mut ledger, 2000).expect("search");
            let wall = started.elapsed().as_secs_f64();
            let calls = probe.calls.load(Ordering::Relaxed).max(1);
            let fg = probe.fg_ns.load(Ordering::Relaxed) as f64 / 1e9;
            eprintln!(
                "n={n} {arm} charged={} probe_calls={calls} wall={wall:.3}s fg={fg:.3}s ms/call={:.4} fg_ms={:.4} overhead_ms={:.4} best={:.3}",
                outcome.charged,
                wall * 1000.0 / calls as f64,
                fg * 1000.0 / calls as f64,
                (wall - fg) * 1000.0 / calls as f64,
                outcome.best
            );
        }
    }
}

fn lj_into(x: &[f64], n: usize, g: &mut [f64]) -> f64 {
    g.fill(0.0);
    let mut e = 0.0;
    for i in 0..n {
        let ix = 3 * i;
        for j in (i + 1)..n {
            let jx = 3 * j;
            let dx = x[ix] - x[jx];
            let dy = x[ix + 1] - x[jx + 1];
            let dz = x[ix + 2] - x[jx + 2];
            let r2 = dx * dx + dy * dy + dz * dz;
            if r2 <= 0.0 {
                continue;
            }
            let inv2 = 1.0 / r2;
            let inv6 = inv2 * inv2 * inv2;
            let inv12 = inv6 * inv6;
            e += 4.0 * (inv12 - inv6);
            let coef = -24.0 * inv2 * (2.0 * inv12 - inv6);
            let gx = coef * dx;
            let gy = coef * dy;
            let gz = coef * dz;
            g[ix] += gx;
            g[ix + 1] += gy;
            g[ix + 2] += gz;
            g[jx] -= gx;
            g[jx + 1] -= gy;
            g[jx + 2] -= gz;
        }
    }
    e
}

fn bench_propose() {
    use rand::SeedableRng;
    use rand::rngs::StdRng;
    let mut rng = StdRng::seed_from_u64(2000);
    let x = random_cluster(75, 0.7, 0.85, &mut rng);
    let classes = vec![0u32; 75];
    let started = Instant::now();
    let projection = csm::propose(x.view(), &classes);
    let wall = started.elapsed().as_secs_f64();
    match projection {
        Some(projection) => eprintln!(
            "propose n=75 wall={wall:.3}s group={} measure={:.6}",
            projection.group, projection.measure
        ),
        None => eprintln!("propose n=75 wall={wall:.3}s none"),
    }
}
