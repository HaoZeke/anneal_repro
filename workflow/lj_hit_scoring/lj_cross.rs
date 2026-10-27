//! One LJ seed under either driver, plus the two swapped starts.
//!
//! `cell` is `lj_board`: `cluster_search::search`, one RNG, a
//! density-0.7 start, the preset relaxation, and `Ledger::stop_below`.
//! `paper` is `paper_controls`: a fresh RNG for
//! `random_cluster_in_radius` at `Config::start_radius`, a second RNG
//! for `run_with_gradient`, and a plain L-BFGS closure. `stop_below`
//! is installed there too, so the run ends at the first hit. The path
//! up to that hit is the unstopped search.
//!
//! `cell-start` keeps the cell start and the continued RNG, and uses
//! the paper relaxation. `paper-start` keeps the paper start and uses
//! `cluster_search::search_from`.
//!
//! `lj_cross <cell|paper|cell-start|paper-start> <n> <derived|recommended> <seed> <budget>`

use anneal_core::methods::cluster_hopping::{
    Config, Ledger, random_cluster, random_cluster_in_radius, run_with_gradient,
};
use anneal_core::methods::cluster_search;
use anneal_core::methods::warm_lbfgs::WarmLbfgs;
use anneal_core::potentials::PairPotential;
use ndarray::{Array1, ArrayView1};
use rand::rngs::StdRng;
use rand::SeedableRng;

const TOLERANCE: f64 = 0.001;

fn reference_for(n: usize) -> f64 {
    match n {
        38 => -173.928427,
        55 => -279.248470,
        75 => -397.492331,
        98 => -543.665361,
        _ => {
            eprintln!("no reference for n={n}");
            std::process::exit(2);
        }
    }
}

fn min_pair(x: ArrayView1<f64>) -> f64 {
    let n = x.len() / 3;
    let mut best = f64::INFINITY;
    for i in 0..n {
        for j in (i + 1)..n {
            let mut d2 = 0.0;
            for k in 0..3 {
                let d = x[3 * i + k] - x[3 * j + k];
                d2 += d * d;
            }
            best = best.min(d2.sqrt());
        }
    }
    best
}

fn radius_of(x: ArrayView1<f64>) -> f64 {
    let n = (x.len() / 3) as f64;
    let mut c = [0.0; 3];
    for i in 0..x.len() / 3 {
        for k in 0..3 {
            c[k] += x[3 * i + k];
        }
    }
    for k in 0..3 {
        c[k] /= n;
    }
    let mut best = 0.0_f64;
    for i in 0..x.len() / 3 {
        let mut d2 = 0.0;
        for k in 0..3 {
            let d = x[3 * i + k] - c[k];
            d2 += d * d;
        }
        best = best.max(d2.sqrt());
    }
    best
}

fn plain_relax<'a>(
    potential: &'a PairPotential,
) -> impl FnMut(&mut Ledger, ArrayView1<f64>, usize) -> (f64, Array1<f64>) + 'a {
    let mut optimiser = WarmLbfgs::default();
    move |led: &mut Ledger, x: ArrayView1<f64>, iterations: usize| {
        optimiser.forget();
        let (value, relaxed, _) = optimiser.minimize(x, iterations, |v| {
            if !led.charge() {
                return None;
            }
            Some(potential.value_and_gradient(v))
        });
        (value, relaxed)
    }
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.len() != 5 {
        eprintln!(
            "usage: lj_cross <cell|paper|cell-start|paper-start> <n> <derived|recommended> <seed> <budget>"
        );
        std::process::exit(2);
    }
    let mode = args[0].as_str();
    let n: usize = args[1].parse().expect("n");
    let arm = args[2].as_str();
    let seed: u64 = args[3].parse().expect("seed");
    let budget: usize = args[4].parse().expect("budget");
    let reference = reference_for(n);
    let cfg = match arm {
        "derived" => Config::derived(n),
        "recommended" => Config::recommended(n),
        _ => {
            eprintln!("arm must be derived or recommended");
            std::process::exit(2);
        }
    };
    let digest = cfg.resolved_sha256().expect("digest");
    let potential = PairPotential::lennard_jones(n);
    let density_radius = (3.0 * n as f64 / (4.0 * std::f64::consts::PI * 0.7)).cbrt();
    let mut ledger = Ledger::new(budget);
    ledger.stop_below(reference + TOLERANCE);

    let outcome = match mode {
        "cell" => cluster_search::search(&potential, &cfg, &mut ledger, seed)
            .unwrap_or_else(|error| {
                eprintln!("search failed: {error}");
                std::process::exit(1);
            })
            .0,
        "paper" => {
            let mut start_rng = StdRng::seed_from_u64(seed);
            let start = random_cluster_in_radius(
                n,
                cfg.start_radius(),
                cfg.min_separation,
                &mut start_rng,
            );
            eprintln!(
                "start placed={} radius_used={:.6} max_r={:.6} min_pair={:.6}",
                start.len() / 3,
                cfg.start_radius(),
                radius_of(start.view()),
                min_pair(start.view())
            );
            let mut relax = plain_relax(&potential);
            let mut grad = |led: &mut Ledger, v: ArrayView1<f64>| {
                if !led.charge() {
                    return None;
                }
                Some(potential.value_and_gradient(v).1)
            };
            let mut rng = StdRng::seed_from_u64(seed);
            run_with_gradient(
                &cfg,
                start.view(),
                &mut ledger,
                &mut relax,
                Some(&mut grad),
                &mut rng,
            )
            .unwrap_or_else(|error| {
                eprintln!("search failed: {error}");
                std::process::exit(1);
            })
        }
        "cell-start" => {
            let mut rng = StdRng::seed_from_u64(seed);
            let start = random_cluster(n, 0.7, cfg.min_separation, &mut rng);
            eprintln!(
                "start placed={} radius_used={:.6} max_r={:.6} min_pair={:.6}",
                start.len() / 3,
                density_radius,
                radius_of(start.view()),
                min_pair(start.view())
            );
            let mut relax = plain_relax(&potential);
            let mut grad = |led: &mut Ledger, v: ArrayView1<f64>| {
                if !led.charge() {
                    return None;
                }
                Some(potential.value_and_gradient(v).1)
            };
            run_with_gradient(
                &cfg,
                start.view(),
                &mut ledger,
                &mut relax,
                Some(&mut grad),
                &mut rng,
            )
            .unwrap_or_else(|error| {
                eprintln!("search failed: {error}");
                std::process::exit(1);
            })
        }
        "paper-start" => {
            let mut start_rng = StdRng::seed_from_u64(seed);
            let start = random_cluster_in_radius(
                n,
                cfg.start_radius(),
                cfg.min_separation,
                &mut start_rng,
            );
            eprintln!(
                "start placed={} radius_used={:.6} max_r={:.6} min_pair={:.6}",
                start.len() / 3,
                cfg.start_radius(),
                radius_of(start.view()),
                min_pair(start.view())
            );
            cluster_search::search_from(&potential, &cfg, &mut ledger, start.view(), seed)
                .unwrap_or_else(|error| {
                    eprintln!("search failed: {error}");
                    std::process::exit(1);
                })
                .0
        }
        _ => {
            eprintln!("unknown mode {mode}");
            std::process::exit(2);
        }
    };
    let hit = outcome.best <= reference + TOLERANCE;
    println!(
        "{mode},{seed},{n},{arm},{budget},{:.6},{},{},{:.6},{digest},start_radius={:.6},density_radius={:.6}",
        outcome.best,
        if hit { 1 } else { 0 },
        outcome.charged,
        reference,
        cfg.start_radius(),
        density_radius,
    );
}
