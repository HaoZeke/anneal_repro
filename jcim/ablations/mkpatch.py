import re
def sub(path, old, new):
    t = open(path).read()
    assert t.count(old) == 1, (path, t.count(old))
    open(path, "w").write(t.replace(old, new))

knock = """            Err(err) => {
                eprintln!("H2H_KNOCKOUT: {err}");
                return 1;
            }
        }
    }
"""
add = knock + """    // `1` turns the symmetry proposals off: the stall symmetrisation, orbit
    // completion on a new basin, and the continuous-symmetry measure. The
    // library drops the `sym` arm on the same variable. Unset leaves the
    // preset.
    if std::env::var("H2H_NOSYM").is_ok_and(|value| value == "1") {
        cfg.symmetrise_on_stall = false;
        cfg.orbit_complete_on_new = false;
        cfg.continuous_symmetry =
            anneal_core::methods::cluster_hopping::ContinuousSymmetry::Off;
    }
"""
sub("examples/h2h_gmin_proof.rs", knock, add)
sub("examples/h2h_morse.rs", knock, add)
old = """    if !cfg.prior_soap {
        kernels.retain(|kernel| !matches!(kernel, ClusterMove::Soap { .. }));
    }
    if cfg.general_collective {
"""
new = """    if !cfg.prior_soap {
        kernels.retain(|kernel| !matches!(kernel, ClusterMove::Soap { .. }));
    }
    // Ablation switch read by the head-to-head examples: `H2H_NOSYM=1` drops
    // the symmetrisation arm. Unset leaves the library as it is.
    if std::env::var("H2H_NOSYM").is_ok_and(|value| value == "1") {
        kernels.retain(|kernel| !matches!(kernel, ClusterMove::Symmetrise(_)));
    }
    if cfg.general_collective {
"""
sub("src/methods/cluster_hopping.rs", old, new)
