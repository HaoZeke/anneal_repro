/* External rgpot xtb engine.
 *
 * Anneal already dlopens rgpot_xtb_create, rgpot_xtb_destroy and
 * rgpot_xtb_force. This file is not part of anneal. It calls the same
 * libtblite that the rebuilt CREST is linked to.
 *
 * A failed singlepoint leaves tblite's results container allocated and its
 * dictionary unallocated. The next get_singlepoint then deallocates that
 * dictionary and aborts. After any context error the calculator, structure,
 * result and context are dropped, so the following geometry starts clean.
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <tblite.h>

static unsigned long long tblite_singlepoints = 0;
static unsigned long long tblite_refused = 0;
static unsigned long long tblite_cold_retries = 0;

static void report_counts(void) {
    fprintf(stderr, "tblite_singlepoints: %llu\n", tblite_singlepoints);
    fprintf(stderr, "tblite_refused: %llu\n", tblite_refused);
    fprintf(stderr, "tblite_cold_retries: %llu\n", tblite_cold_retries);
}

enum { GFN2_METHOD = 3 };

/* CREST sets the calculator iteration cap to 500 and leaves the mixer
 * input at tblite's default, so the Broyden history is 250. Setting the
 * cap through the C API also writes that 500 into the mixer, and the
 * history then grows with the square of the cycle count. One carried
 * guess that never converged took 3.1 s; the same geometry from a fresh
 * guess converged. History 250 is CREST's mixer, and it is long enough
 * for that converged energy. */
enum { MIXER_MEMORY = 250 };

/* A local step reuses the previous density and converges in a handful of
 * cycles. A bad guess does not converge at all, and the mixer cost of
 * running it out to 500 cycles was about 3 s. Try the carried guess for
 * this many cycles, which is enough for every converged call on the
 * prism trajectory. If it has not converged, drop it and repeat from a
 * SAD guess. A call that converges inside this cap is unchanged. */
enum { WARM_SCC_CYCLES = 100 };

/* tblite's own Kelvin-to-Hartree factor (api/calculator.f90). */
static const double KELVIN_TO_HARTREE = 3.166808578545117e-6;

/* ASE 3.29.0 units, so an eV report matches that conversion and no other. */
static const double HARTREE_EV = 27.211386245988;
static const double BOHR_ANG = 0.529177210903;

typedef struct {
    int method;
    double accuracy;
    double electronic_temperature;
    int max_iterations;
    double charge;
    int uhf;
} xtb_config;

typedef struct {
    xtb_config cfg;
    tblite_context ctx;
    tblite_structure mol;
    tblite_calculator calc;
    tblite_result res;
    int nat;
    int ready;
    /* A failed geometry is handed back once. eindir asks for the gradient
     * after the energy, and a refusal clears its fused cache, so the same
     * coordinates would be sent through tblite again. */
    int fail_valid;
    int fail_rc;
    long fail_len;
    long fail_cap;
    double *fail_pos;
} engine;

static void note_library(void) {
    static int noted = 0;
    FILE *maps;
    char line[1024];
    if (noted) {
        return;
    }
    noted = 1;
    fprintf(stderr, "tblite_api_version: %d\n", tblite_get_version());
    fprintf(stderr, "tblite_source: fa8a4416e8fe093d0075bc10ac875494c2a449a9\n");
    maps = fopen("/proc/self/maps", "r");
    if (!maps) {
        return;
    }
    while (fgets(line, sizeof line, maps)) {
        if (strstr(line, "libtblite")) {
            char *path = strchr(line, '/');
            if (path) {
                path[strcspn(path, "\n")] = 0;
                fprintf(stderr, "tblite_library: %s\n", path);
                break;
            }
        }
    }
    fclose(maps);
}

static void drop_engine(engine *pot) {
    if (pot->res) {
        tblite_delete_result(&pot->res);
    }
    if (pot->calc) {
        tblite_delete_calculator(&pot->calc);
    }
    if (pot->mol) {
        tblite_delete_structure(&pot->mol);
    }
    if (pot->ctx) {
        tblite_delete_context(&pot->ctx);
    }
    pot->res = NULL;
    pot->calc = NULL;
    pot->mol = NULL;
    pot->ctx = NULL;
    pot->ready = 0;
}

static int open_context(engine *pot, char *err, size_t err_len) {
    pot->ctx = tblite_new_context();
    if (!pot->ctx) {
        snprintf(err, err_len, "tblite_new_context failed");
        return 1;
    }
    tblite_set_context_verbosity(pot->ctx, 0);
    tblite_set_context_color(pot->ctx, 0);
    return 0;
}

static int build_calculator(engine *pot, const int *numbers, const double *positions_bohr,
                            char *err, size_t err_len) {
    tblite_error error = tblite_new_error();
    double charge = pot->cfg.charge;
    int uhf = pot->cfg.uhf;
    double etemp = pot->cfg.electronic_temperature * KELVIN_TO_HARTREE;
    if (!error) {
        snprintf(err, err_len, "tblite_new_error failed");
        return 1;
    }
    pot->mol = tblite_new_structure(error, pot->nat, numbers, positions_bohr, &charge, &uhf,
                                    NULL, NULL);
    if (tblite_check_error(error) || !pot->mol) {
        tblite_get_error(error, err, &(int){(int)err_len});
        tblite_delete_error(&error);
        return 1;
    }
    if (pot->cfg.method != GFN2_METHOD) {
        snprintf(err, err_len, "only GFN2 method 3 is built, got %d", pot->cfg.method);
        tblite_delete_error(&error);
        return 1;
    }
    pot->calc = tblite_new_gfn2_calculator(pot->ctx, pot->mol, NULL);
    if (tblite_check_context(pot->ctx) || !pot->calc) {
        tblite_get_context_error(pot->ctx, err, &(int){(int)err_len});
        tblite_delete_error(&error);
        return 1;
    }
    tblite_set_calculator_accuracy(pot->ctx, pot->calc, pot->cfg.accuracy);
    tblite_set_calculator_max_iter(pot->ctx, pot->calc, pot->cfg.max_iterations);
    tblite_set_calculator_mixer_memory(pot->ctx, pot->calc, MIXER_MEMORY);
    tblite_set_calculator_temperature(pot->ctx, pot->calc, etemp);
    if (tblite_check_context(pot->ctx)) {
        tblite_get_context_error(pot->ctx, err, &(int){(int)err_len});
        tblite_delete_error(&error);
        return 1;
    }
    tblite_delete_error(&error);
    pot->ready = 1;
    return 0;
}

void *rgpot_xtb_create(const xtb_config *cfg, char *err, size_t err_len) {
    engine *pot;
    if (!cfg || !err || err_len == 0) {
        return NULL;
    }
    err[0] = 0;
    pot = calloc(1, sizeof *pot);
    if (!pot) {
        snprintf(err, err_len, "out of memory");
        return NULL;
    }
    pot->cfg = *cfg;
    note_library();
    fprintf(stderr,
            "tblite_engine: method %d accuracy %.8g etemp_K %.8g maxiter %d mixer_memory %d "
            "charge %.8g uhf %d hartree_eV %.15g bohr_A %.15g gas_phase 1\n",
            pot->cfg.method, pot->cfg.accuracy, pot->cfg.electronic_temperature,
            pot->cfg.max_iterations, MIXER_MEMORY, pot->cfg.charge, pot->cfg.uhf, HARTREE_EV,
            BOHR_ANG);
    if (open_context(pot, err, err_len)) {
        free(pot);
        return NULL;
    }
    return pot;
}

void rgpot_xtb_destroy(void *handle) {
    engine *pot = handle;
    if (!pot) {
        return;
    }
    drop_engine(pot);
    free(pot->fail_pos);
    free(pot);
    report_counts();
}

static void remember_failure(engine *pot, long nat, const double *positions, int rc) {
    size_t bytes = (size_t)nat * 3 * sizeof(double);
    if (pot->fail_cap < nat || !pot->fail_pos) {
        double *grown = realloc(pot->fail_pos, bytes);
        if (!grown) {
            pot->fail_valid = 0;
            return;
        }
        pot->fail_pos = grown;
        pot->fail_cap = nat;
    }
    memcpy(pot->fail_pos, positions, bytes);
    pot->fail_len = nat;
    pot->fail_rc = rc;
    pot->fail_valid = 1;
}

static void set_scc_limits(engine *pot, int cycles) {
    tblite_set_calculator_max_iter(pot->ctx, pot->calc, cycles);
    tblite_set_calculator_mixer_memory(pot->ctx, pot->calc, MIXER_MEMORY);
}

int rgpot_xtb_force(void *handle, long nat, const double *positions, const int *numbers,
                    double *forces, double *energy, double *variance, const double *box) {
    engine *pot = handle;
    double *bohr = NULL;
    double *gradient = NULL;
    tblite_error error = NULL;
    char message[512];
    long i;
    (void)box;
    if (!pot || nat <= 0 || !positions || !numbers || !forces || !energy || !variance) {
        return 2;
    }
    if (pot->fail_valid && pot->fail_len == nat &&
        memcmp(pot->fail_pos, positions, (size_t)nat * 3 * sizeof(double)) == 0) {
        fprintf(stderr, "tblite_repeat: same geometry after rc %d, not sent again\n", pot->fail_rc);
        return pot->fail_rc;
    }
    pot->fail_valid = 0;
    if (pot->ready && pot->nat != (int)nat) {
        drop_engine(pot);
        if (open_context(pot, message, sizeof message)) {
            fprintf(stderr, "tblite_error: %s\n", message);
            return 3;
        }
    }
    pot->nat = (int)nat;
    bohr = malloc((size_t)nat * 3 * sizeof *bohr);
    gradient = calloc((size_t)nat * 3, sizeof *gradient);
    if (!bohr || !gradient) {
        free(bohr);
        free(gradient);
        return 4;
    }
    for (i = 0; i < nat * 3; i++) {
        bohr[i] = positions[i] / BOHR_ANG;
    }
    if (!pot->ready) {
        if (build_calculator(pot, numbers, bohr, message, sizeof message)) {
            fprintf(stderr, "tblite_error: %s\n", message);
            drop_engine(pot);
            open_context(pot, message, sizeof message);
            free(bohr);
            free(gradient);
            remember_failure(pot, nat, positions, 5);
            return 5;
        }
    } else {
        error = tblite_new_error();
        tblite_update_structure_geometry(error, pot->mol, bohr, NULL);
        if (!error || tblite_check_error(error)) {
            if (error) {
                tblite_get_error(error, message, &(int){(int)sizeof message});
                tblite_delete_error(&error);
            }
            fprintf(stderr, "tblite_error: geometry update: %s\n", message);
            drop_engine(pot);
            open_context(pot, message, sizeof message);
            free(bohr);
            free(gradient);
            remember_failure(pot, nat, positions, 6);
            return 6;
        }
        tblite_delete_error(&error);
        error = NULL;
    }
    int warm = pot->res != NULL;
    if (!pot->res) {
        pot->res = tblite_new_result();
    }
    if (!pot->res) {
        free(bohr);
        free(gradient);
        return 7;
    }
    if (warm) {
        int cycles = pot->cfg.max_iterations;
        if (cycles > WARM_SCC_CYCLES) {
            cycles = WARM_SCC_CYCLES;
        }
        set_scc_limits(pot, cycles);
    }
    tblite_singlepoints++;
    tblite_get_singlepoint(pot->ctx, pot->mol, pot->calc, pot->res);
    if (warm && tblite_check_context(pot->ctx)) {
        /* The carried density did not converge. A fresh SAD guess is a
         * different calculation of this same geometry, not a second
         * ledger charge. */
        tblite_cold_retries++;
        fprintf(stderr, "tblite_cold_retry: carried guess did not converge in %d cycles\n",
                WARM_SCC_CYCLES);
        drop_engine(pot);
        if (open_context(pot, message, sizeof message) ||
            build_calculator(pot, numbers, bohr, message, sizeof message)) {
            fprintf(stderr, "tblite_error: %s\n", message);
            free(bohr);
            free(gradient);
            remember_failure(pot, nat, positions, 8);
            return 8;
        }
        pot->res = tblite_new_result();
        if (!pot->res) {
            free(bohr);
            free(gradient);
            return 7;
        }
        tblite_singlepoints++;
        tblite_get_singlepoint(pot->ctx, pot->mol, pot->calc, pot->res);
    }
    if (tblite_check_context(pot->ctx)) {
        tblite_refused++;
        tblite_get_context_error(pot->ctx, message, &(int){(int)sizeof message});
        fprintf(stderr, "tblite_refused: %s\n", message);
        /* Drop the result before the next call. Leaving it allocated with an
         * unallocated dictionary makes check_results abort the process. */
        drop_engine(pot);
        open_context(pot, message, sizeof message);
        free(bohr);
        free(gradient);
        remember_failure(pot, nat, positions, 8);
        return 8;
    }
    error = tblite_new_error();
    tblite_get_result_energy(error, pot->res, energy);
    if (error && tblite_check_error(error)) {
        tblite_get_error(error, message, &(int){(int)sizeof message});
        fprintf(stderr, "tblite_error: energy: %s\n", message);
        tblite_delete_error(&error);
        drop_engine(pot);
        open_context(pot, message, sizeof message);
        free(bohr);
        free(gradient);
        remember_failure(pot, nat, positions, 9);
        return 9;
    }
    tblite_delete_error(&error);
    error = tblite_new_error();
    tblite_get_result_gradient(error, pot->res, gradient);
    if (error && tblite_check_error(error)) {
        tblite_get_error(error, message, &(int){(int)sizeof message});
        fprintf(stderr, "tblite_error: gradient: %s\n", message);
        tblite_delete_error(&error);
        drop_engine(pot);
        open_context(pot, message, sizeof message);
        free(bohr);
        free(gradient);
        remember_failure(pot, nat, positions, 10);
        return 10;
    }
    if (error) {
        tblite_delete_error(&error);
    }
    *energy *= HARTREE_EV;
    for (i = 0; i < nat * 3; i++) {
        forces[i] = -gradient[i] * HARTREE_EV / BOHR_ANG;
    }
    *variance = 0.0;
    free(bohr);
    free(gradient);
    return 0;
}
