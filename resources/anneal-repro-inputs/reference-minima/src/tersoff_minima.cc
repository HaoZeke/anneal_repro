// Reference minima for the 1989 Tersoff Si-C kernel.
//
// The eight-atom diamond is the cell used by TersoffSiCTest.cc. The
// tabulated lattice constants are scanned and then refined. The numbers
// come from energyAndGradient on that kernel.

#include <algorithm>
#include <cmath>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>

#include "rgpot/Tersoff/TersoffSiC.hpp"

namespace {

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

Eval evaluate(rgpot::TersoffSiC &pot, double a0, int z) {
  const auto pos = diamond(1, a0);
  const std::size_t n = pos.size() / 3;
  const double box[9] = {a0, 0, 0, 0, a0, 0, 0, 0, a0};
  std::vector<int> types(n, z);
  std::vector<double> grad(pos.size(), 0.0);
  double energy = 0.0;
  pot.energyAndGradient(pos.data(), types.data(), box, n, &energy, grad.data());
  Eval out;
  out.energy = energy;
  for (double g : grad) {
    out.max_abs_gradient = std::max(out.max_abs_gradient, std::abs(g));
  }
  return out;
}

double refine(rgpot::TersoffSiC &pot, int z, double left, double right) {
  const double phi = (std::sqrt(5.0) - 1.0) / 2.0;
  double a = left;
  double b = right;
  double c = b - phi * (b - a);
  double d = a + phi * (b - a);
  double fc = evaluate(pot, c, z).energy;
  double fd = evaluate(pot, d, z).energy;
  for (int it = 0; it < 80; ++it) {
    if (fc < fd) {
      b = d;
      d = c;
      fd = fc;
      c = b - phi * (b - a);
      fc = evaluate(pot, c, z).energy;
    } else {
      a = c;
      c = d;
      fc = fd;
      d = a + phi * (b - a);
      fd = evaluate(pot, d, z).energy;
    }
  }
  return 0.5 * (a + b);
}

void write_xyz(const std::string &path, double a0, const std::string &element,
               const std::string &comment) {
  const auto pos = diamond(1, a0);
  std::ofstream out(path);
  out.setf(std::ios::scientific);
  out.precision(16);
  out << (pos.size() / 3) << "\n" << comment << "\n";
  for (std::size_t i = 0; i < pos.size(); i += 3) {
    out << element << " " << pos[i] << " " << pos[i + 1] << " " << pos[i + 2]
        << "\n";
  }
}

void one(rgpot::TersoffSiC &pot, const std::string &name, int z, double a_tab,
         const std::string &dir) {
  const Eval tab = evaluate(pot, a_tab, z);
  double best_a = a_tab;
  double best_e = tab.energy;
  const int nscan = 401;
  const double lo = 0.90 * a_tab;
  const double hi = 1.10 * a_tab;
  for (int i = 0; i < nscan; ++i) {
    const double a = lo + (hi - lo) * static_cast<double>(i) / (nscan - 1);
    const double e = evaluate(pot, a, z).energy;
    if (e < best_e) {
      best_e = e;
      best_a = a;
    }
  }
  const double step = (hi - lo) / (nscan - 1);
  const double refined = refine(pot, z, best_a - step, best_a + step);
  const Eval min = evaluate(pot, refined, z);
  const double n = 8.0;
  std::cout << name << "_tabulated_a0_A " << a_tab << "\n";
  std::cout << name << "_tabulated_energy_eV " << tab.energy << "\n";
  std::cout << name << "_tabulated_eV_per_atom " << (tab.energy / n) << "\n";
  std::cout << name << "_tabulated_max_abs_gradient " << tab.max_abs_gradient
            << "\n";
  std::cout << name << "_scan_points " << nscan << "\n";
  std::cout << name << "_scan_a0_low_A " << lo << "\n";
  std::cout << name << "_scan_a0_high_A " << hi << "\n";
  std::cout << name << "_minimum_a0_A " << refined << "\n";
  std::cout << name << "_minimum_energy_eV " << min.energy << "\n";
  std::cout << name << "_minimum_eV_per_atom " << (min.energy / n) << "\n";
  std::cout << name << "_minimum_max_abs_gradient " << min.max_abs_gradient
            << "\n";
  const Eval left = evaluate(pot, refined * (1.0 - 1.0e-6), z);
  const Eval right = evaluate(pot, refined * (1.0 + 1.0e-6), z);
  std::cout << name << "_lower_than_1em6_neighbours "
            << ((min.energy <= left.energy && min.energy <= right.energy) ? 1 : 0)
            << "\n";
  write_xyz(dir + "/" + name + "-diamond-8.xyz", refined,
            name == "si" ? "Si" : "C",
            name + " Tersoff diamond at the scanned lattice minimum");
}

} // namespace

int main(int argc, char **argv) {
  if (argc != 2) {
    std::cerr << "usage: tersoff_minima out_dir\n";
    return 2;
  }
  std::cout.setf(std::ios::scientific);
  std::cout.precision(16);
  rgpot::TersoffSiC pot;
  one(pot, "si", 14, 5.432, argv[1]);
  one(pot, "c", 6, 3.5656, argv[1]);
  return 0;
}
