// Sutton-Chen 10-8 reference energies at the v3 tip.
//
// Bulk scales use sutton_chen_scales. Cluster energies use
// rgpot_sutton_chen_force. The relaxation step is the one in
// CppCore/examples/relax_sutton_chen.cc at this commit.

#include <algorithm>
#include <cmath>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

#include "rgpot/SuttonChen/SuttonChenScales.hpp"

namespace {

struct Geometry {
  std::vector<double> x;
  double epsilon = 0.0;
  double c = 0.0;
  double a = 0.0;
  int n = 0;
  int m = 0;
};

Geometry read_points(const std::string &path) {
  std::ifstream in(path);
  if (!in) {
    throw std::runtime_error("cannot open " + path);
  }
  Geometry out;
  std::string line;
  if (!std::getline(in, line)) {
    throw std::runtime_error("empty " + path);
  }
  {
    std::istringstream header(line);
    double n = 0.0;
    double m = 0.0;
    if (!(header >> out.epsilon >> out.c >> out.a >> n >> m)) {
      throw std::runtime_error("bad header " + path);
    }
    out.n = static_cast<int>(std::lround(n));
    out.m = static_cast<int>(std::lround(m));
  }
  while (std::getline(in, line)) {
    std::istringstream row(line);
    double x = 0.0;
    double y = 0.0;
    double z = 0.0;
    if (row >> x >> y >> z) {
      out.x.push_back(x);
      out.x.push_back(y);
      out.x.push_back(z);
    }
  }
  return out;
}

double max_abs(const std::vector<double> &v) {
  double m = 0.0;
  for (double value : v) {
    m = std::max(m, std::abs(value));
  }
  return m;
}

struct Relaxed {
  double initial = 0.0;
  double energy = 0.0;
  double max_force = 0.0;
  int iterations = 0;
  std::vector<double> x;
};

Relaxed relax(const rgpot_sc_config &raw, std::vector<double> x, double lattice) {
  const auto natoms = static_cast<int32_t>(x.size() / 3);
  std::vector<double> forces(x.size(), 0.0);
  double energy = 0.0;
  if (rgpot_sutton_chen_force(&raw, natoms, x.data(), nullptr, &energy,
                              forces.data()) != 0) {
    throw std::runtime_error("force call failed");
  }
  Relaxed out;
  out.initial = energy;
  out.x = x;
  double step = 1.0e-3 * lattice;
  const double move_cap = 0.05 * lattice;
  for (int iter = 0; iter < 20000; ++iter) {
    out.iterations = iter;
    const double mf = max_abs(forces);
    out.max_force = mf;
    out.energy = energy;
    if (mf < 1.0e-8) {
      break;
    }
    double disp = step;
    if (disp * mf > move_cap) {
      disp = move_cap / mf;
    }
    std::vector<double> trial = out.x;
    for (std::size_t i = 0; i < trial.size(); ++i) {
      trial[i] += disp * forces[i];
    }
    double next = 0.0;
    std::vector<double> next_forces(trial.size(), 0.0);
    if (rgpot_sutton_chen_force(&raw, natoms, trial.data(), nullptr, &next,
                                next_forces.data()) != 0) {
      throw std::runtime_error("force call failed");
    }
    if (next < energy) {
      out.x.swap(trial);
      forces.swap(next_forces);
      energy = next;
      step = disp * 1.2;
    } else {
      step = disp * 0.5;
    }
    if (!(step > 0.0)) {
      break;
    }
  }
  out.energy = energy;
  out.max_force = max_abs(forces);
  return out;
}

void write_xyz(const std::string &path, const std::string &element,
               const std::vector<double> &x, const std::string &comment) {
  std::ofstream out(path);
  out.setf(std::ios::scientific);
  out.precision(16);
  out << (x.size() / 3) << "\n" << comment << "\n";
  for (std::size_t i = 0; i < x.size(); i += 3) {
    out << element << " " << x[i] << " " << x[i + 1] << " " << x[i + 2] << "\n";
  }
}

void print_scales(const std::string &name, const rgpot::SuttonChenConfig &cfg) {
  const auto scales = rgpot::sutton_chen_scales(cfg);
  const double here = rgpot::sutton_chen_fcc_energy(cfg, scales.nearest_neighbor);
  const double left = rgpot::sutton_chen_fcc_energy(
      cfg, scales.nearest_neighbor * (1.0 - 1.0e-4));
  const double right = rgpot::sutton_chen_fcc_energy(
      cfg, scales.nearest_neighbor * (1.0 + 1.0e-4));
  std::cout << name << "_epsilon " << cfg.epsilon << "\n";
  std::cout << name << "_a " << cfg.a << "\n";
  std::cout << name << "_c " << cfg.c << "\n";
  std::cout << name << "_n " << cfg.n << "\n";
  std::cout << name << "_m " << cfg.m << "\n";
  std::cout << name << "_nearest_neighbor " << scales.nearest_neighbor << "\n";
  std::cout << name << "_well_depth " << scales.well_depth << "\n";
  std::cout << name << "_fcc_energy_per_atom " << here << "\n";
  std::cout << name << "_fcc_lower_than_1em4_neighbours "
            << ((here < left && here < right) ? 1 : 0) << "\n";
}

void print_relax(const std::string &name, const Relaxed &got) {
  std::cout << name << "_atoms " << (got.x.size() / 3) << "\n";
  std::cout << name << "_initial_energy " << got.initial << "\n";
  std::cout << name << "_relaxed_energy " << got.energy << "\n";
  std::cout << name << "_max_force " << got.max_force << "\n";
  std::cout << name << "_iterations " << got.iterations << "\n";
}

} // namespace

int main(int argc, char **argv) {
  if (argc != 4) {
    std::cerr << "usage: sc_minima pt38 pt75 out_dir\n";
    return 2;
  }
  std::cout.setf(std::ios::scientific);
  std::cout.precision(16);
  const std::string dir = argv[3];
  print_scales("reduced", rgpot::SuttonChenConfig{});
  const auto pt = rgpot::sutton_chen_platinum();
  const auto au = rgpot::sutton_chen_gold();
  print_scales("pt", pt);
  print_scales("au", au);

  const Geometry files[] = {read_points(argv[1]), read_points(argv[2])};
  const char *tags[] = {"38", "75"};
  for (int which = 0; which < 2; ++which) {
    const Geometry &geo = files[which];
    const std::string tag = tags[which];
    std::cout << "deposited_" << tag << "_epsilon " << geo.epsilon << "\n";
    std::cout << "deposited_" << tag << "_c " << geo.c << "\n";
    std::cout << "deposited_" << tag << "_a " << geo.a << "\n";
    std::cout << "deposited_" << tag << "_n " << geo.n << "\n";
    std::cout << "deposited_" << tag << "_m " << geo.m << "\n";

    rgpot_sc_config reduced{geo.epsilon, geo.c, geo.a, geo.n, geo.m, 0.0, 0};
    const Relaxed red = relax(reduced, geo.x, 1.0);
    print_relax("reduced_" + tag, red);
    write_xyz(dir + "/sc-reduced-" + tag + ".xyz", "X", red.x,
              "reduced Sutton-Chen relaxation of the deposited geometry");

    std::vector<double> pt_x = geo.x;
    for (double &v : pt_x) {
      v *= pt.a;
    }
    rgpot_sc_config pt_cfg{pt.epsilon, pt.c, pt.a, pt.n, pt.m, 0.0, 0};
    const Relaxed pt_rel = relax(pt_cfg, pt_x, pt.a);
    print_relax("pt_" + tag, pt_rel);
    write_xyz(dir + "/pt" + tag + "-sc.xyz", "Pt", pt_rel.x,
              "platinum Sutton-Chen relaxation, deposited coordinates times a_Pt");

    const double compressed = au.a / pt.a;
    std::vector<double> au_compressed = geo.x;
    for (double &v : au_compressed) {
      v *= compressed;
    }
    rgpot_sc_config au_cfg{au.epsilon, au.c, au.a, au.n, au.m, 0.0, 0};
    const Relaxed au_from_ratio = relax(au_cfg, au_compressed, au.a);
    print_relax("au_ratio_" + tag, au_from_ratio);
    std::cout << "au_ratio_" << tag << "_scale " << compressed << "\n";
    write_xyz(dir + "/au" + tag + "-sc-from-aAu-over-aPt.xyz", "Au",
              au_from_ratio.x,
              "gold Sutton-Chen relaxation from deposited times a_Au/a_Pt");

    std::vector<double> au_x = geo.x;
    for (double &v : au_x) {
      v *= au.a;
    }
    const Relaxed au_rel = relax(au_cfg, au_x, au.a);
    print_relax("au_" + tag, au_rel);
    std::cout << "au_" << tag << "_scale " << au.a << "\n";
    write_xyz(dir + "/au" + tag + "-sc.xyz", "Au", au_rel.x,
              "gold Sutton-Chen relaxation, deposited coordinates times a_Au");
  }
  return 0;
}
