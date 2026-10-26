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
    if args.len() != 4 {
        eprintln!("usage: lj_board <n> <derived|recommended> <seed> <budget>");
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
    ledger.stop_below(reference + TOLERANCE);
    let started = Instant::now();
    let (outcome, _stats) = cluster_search::search(&potential, &cfg, &mut ledger, seed)
        .unwrap_or_else(|error| {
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
