//! One-seed gate runner. Not part of the crate. One process, one thread.
//!
//! `lj_gate <n> <derived|recommended> <seed> <budget>`
//!
//! The start and the search draw from one `StdRng` inside
//! `optimize_with_gradient`. Writes one CSV row to stdout:
//! seed,n,arm,budget,best,hit,force_count,force_to_hit,wall_seconds,config_digest,reference,tolerance

use anneal_core::methods::cluster_hopping::{Config, Ledger, optimize_with_gradient};
use anneal_core::methods::warm_lbfgs::WarmLbfgs;
use anneal_core::potentials::PairPotential;
use ndarray::ArrayView1;
use std::time::Instant;

const TOLERANCE: f64 = 0.001;

fn reference_for(n: usize) -> f64 {
    match n {
        38 => -173.928427,
        55 => -279.248470,
        75 => -397.492331,
        98 => -543.665361,
        _ => {
            eprintln!("no deposited reference for n={n}");
            std::process::exit(2);
        }
    }
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.len() != 4 {
        eprintln!("usage: lj_gate <n> <derived|recommended> <seed> <budget>");
        std::process::exit(2);
    }
    let n: usize = args[0].parse().expect("n");
    let arm = args[1].as_str();
    let seed: u64 = args[2].parse().expect("seed");
    let budget: usize = args[3].parse().expect("budget");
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
    // Stop once the deposited minimum is reached, so a hit does not spend
    // the rest of the budget. A miss runs to the budget.
    ledger.stop_below(reference + TOLERANCE);
    let mut optimiser = WarmLbfgs::default();
    let mut first_hit: Option<usize> = None;
    let mut relax = |led: &mut Ledger, x: ArrayView1<f64>, iterations: usize| {
        optimiser.forget();
        let (value, relaxed, _) = optimiser.minimize(x, iterations, |v| {
            if !led.charge() {
                return None;
            }
            Some(potential.value_and_gradient(v))
        });
        if first_hit.is_none() && value <= reference + TOLERANCE {
            first_hit = Some(led.spent());
        }
        (value, relaxed)
    };
    let mut grad = |led: &mut Ledger, v: ArrayView1<f64>| {
        if !led.charge() {
            return None;
        }
        Some(potential.value_and_gradient(v).1)
    };
    let started = Instant::now();
    let outcome = optimize_with_gradient(&cfg, &mut ledger, &mut relax, Some(&mut grad), seed)
        .expect("finite start");
    let wall = started.elapsed().as_secs_f64();
    let threshold = reference + TOLERANCE;
    let force_to_hit = first_hit.or_else(|| {
        outcome
            .improvements
            .iter()
            .find(|(_, _, _, energy)| *energy <= threshold)
            .map(|(_, spent, _, _)| *spent)
    });
    let hit = outcome.best <= threshold;
    if std::env::var("LJ_GATE_DIAG").is_ok() {
        use std::collections::BTreeMap;
        let mut counts: BTreeMap<&str, usize> = BTreeMap::new();
        for step in &outcome.accepted_transitions {
            *counts.entry(step.action.as_str()).or_default() += 1;
            if step.action == "stall-growth" {
                eprintln!(
                    "ADOPT {} {:.6} -> {:.6} adopted {}",
                    step.action, step.from_energy, step.to_energy, step.adopted
                );
            }
        }
        eprintln!("actions {counts:?}");
        eprintln!(
            "improvements {} min {}",
            outcome.improvements.len(),
            outcome
                .improvements
                .iter()
                .map(|row| row.3)
                .fold(f64::INFINITY, f64::min)
        );
    }
    let force_cell = force_to_hit
        .map(|value| value.to_string())
        .unwrap_or_else(|| "-".to_string());
    println!(
        "{seed},{n},{arm},{budget},{:.12},{hit},{},{force_cell},{wall:.6},{digest},{reference:.6},{TOLERANCE}",
        outcome.best, outcome.charged,
    );
}
