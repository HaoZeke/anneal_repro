// Reference minima for Stillinger-Weber silicon, built against the v3 kernel.
//
// The diamond cell and the pair-minimum bond length follow SWSiTest.cc at
// the same commit. This file only calls that kernel.

#include <algorithm>
#include <cmath>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>

#include "rgpot/StillingerWeber/SWSi.hpp"

namespace {

double df2du(double u) {
  const double s = 1.0 / (u - rgpot::StillingerWeberSi::kCut);
  const double inv = 1.0 / u;
  const double um4 = inv * inv * inv * inv;
  const double g = rgpot::StillingerWeberSi::kB * um4 - 1.0;
  const double es = std::exp(s);
  const double dgdu =
      -rgpot::StillingerWeberSi::kP * rgpot::StillingerWeberSi::kB * um4 * inv;
  return rgpot::StillingerWeberSi::kA * es * (dgdu - g * s * s);
}

double pair_minimum_u() {
  double u = 1.12;
  for (int it = 0; it < 12; ++it) {
    const double h = 1e-7;
    const double d1 = df2du(u);
    const double d2 = (df2du(u + h) - df2du(u - h)) / (2.0 * h);
    u -= d1 / d2;
  }
  return u;
}

std::vector<double> diamond(int nrep, double a0) {
  const double basis[8][3] = {{0.0, 0.0, 0.0},    {0.5, 0.5, 0.0},
                              {0.5, 0.0, 0.5},    {0.0, 0.5, 0.5},
                              {0.25, 0.25, 0.25}, {0.75, 0.75, 0.25},
                              {0.75, 0.25, 0.75}, {0.25, 0.75, 0.75}};
  std::vector<double> pos;
  for (int ix = 0; ix < nrep; ++ix) {
    for (int iy = 0; iy < nrep; ++iy) {
      for (int iz = 0; iz < nrep; ++iz) {
        for (const auto &b : basis) {
          pos.push_back((ix + b[0]) * a0);
          pos.push_back((iy + b[1]) * a0);
          pos.push_back((iz + b[2]) * a0);
        }
      }
    }
  }
  return pos;
}

struct Eval {
  double energy = 0.0;
  double max_abs_gradient = 0.0;
};

Eval evaluate(rgpot::StillingerWeberSi &pot, double a0) {
  const auto pos = diamond(1, a0);
  const std::size_t n = pos.size() / 3;
  const double box[9] = {a0, 0, 0, 0, a0, 0, 0, 0, a0};
  std::vector<double> grad(pos.size(), 0.0);
  double energy = 0.0;
  pot.energyAndGradient(pos.data(), nullptr, box, n, &energy, grad.data());
  Eval out;
  out.energy = energy;
  for (double g : grad) {
    out.max_abs_gradient = std::max(out.max_abs_gradient, std::abs(g));
  }
  return out;
}

void write_xyz(const std::string &path, double a0, const std::string &comment) {
  const auto pos = diamond(1, a0);
  std::ofstream out(path);
  out.setf(std::ios::scientific);
  out.precision(16);
  out << (pos.size() / 3) << "\n" << comment << "\n";
  for (std::size_t i = 0; i < pos.size(); i += 3) {
    out << "Si " << pos[i] << " " << pos[i + 1] << " " << pos[i + 2] << "\n";
  }
}

} // namespace

int main(int argc, char **argv) {
  if (argc != 2) {
    std::cerr << "usage: sw_minima out_dir\n";
    return 2;
  }
  const std::string dir = argv[1];
  const double u = pair_minimum_u();
  const double sigma = rgpot::StillingerWeberSi::kSigma;
  const double epsilon = rgpot::StillingerWeberSi::kEpsilon;
  const double a0 = u * sigma * 4.0 / std::sqrt(3.0);
  rgpot::StillingerWeberSi pot;
  const Eval at = evaluate(pot, a0);
  const Eval lo = evaluate(pot, a0 * (1.0 - 1.0e-4));
  const Eval hi = evaluate(pot, a0 * (1.0 + 1.0e-4));
  const double n = 8.0;
  std::cout.setf(std::ios::scientific);
  std::cout.precision(16);
  std::cout << "epsilon_eV " << epsilon << "\n";
  std::cout << "sigma_A " << sigma << "\n";
  std::cout << "pair_minimum_u " << u << "\n";
  std::cout << "diamond_a0_A " << a0 << "\n";
  std::cout << "diamond_bond_A " << (u * sigma) << "\n";
  std::cout << "diamond_atoms 8\n";
  std::cout << "diamond_energy_eV " << at.energy << "\n";
  std::cout << "diamond_energy_eV_per_atom " << (at.energy / n) << "\n";
  std::cout << "diamond_energy_over_epsilon " << (at.energy / n / epsilon) << "\n";
  std::cout << "diamond_max_abs_gradient " << at.max_abs_gradient << "\n";
  std::cout << "energy_at_a0_minus_1em4 " << lo.energy << "\n";
  std::cout << "energy_at_a0_plus_1em4 " << hi.energy << "\n";
  std::cout << "lower_than_both_neighbours "
            << ((at.energy < lo.energy && at.energy < hi.energy) ? 1 : 0) << "\n";
  write_xyz(dir + "/si-sw-diamond-8.xyz", a0,
            "Stillinger-Weber Si diamond at the pair-minimum bond length");
  return 0;
}
