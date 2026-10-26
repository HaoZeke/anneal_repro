# Bundle chain for da7f9422

The base is adfcec345f6f021f335df2ded3cb842c1edcfd4d. That is the current tip of
public HaoZeke/anneal develop (GitHub compare develop...adfcec34: identical,
checked Oct 26, 2026, 4:25 PM CT). It is not on main, which is 92 commits behind.

1. anneal-fix-lj75-packing-bank-70520413.bundle (copied from ../anneal-lj75-lj98-v3/)
   requires adfcec34. Tip 70520413 on fix/lj75-packing-bank.
2. anneal-fix-lj-csm-move-da7f9422.bundle requires 70520413. Tip da7f9422.

Verify from a fresh clone:

    git clone --branch develop https://github.com/HaoZeke/anneal.git
    cd anneal
    git bundle verify ../anneal-fix-lj75-packing-bank-70520413.bundle
    git fetch ../anneal-fix-lj75-packing-bank-70520413.bundle HEAD:refs/heads/fix/lj75-packing-bank
    git bundle verify ../anneal-fix-lj-csm-move-da7f9422.bundle
    git fetch ../anneal-fix-lj-csm-move-da7f9422.bundle HEAD:refs/heads/fix/lj-csm-move
