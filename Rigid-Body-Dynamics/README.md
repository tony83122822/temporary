# Rigid body dynamics, from exponentials to contact

Thirteen lectures that build one working simulator in Python: Lie groups, product of exponentials, Newton–Euler algorithms, integration, contact, friction and control. You need calculus, linear algebra and control theory.

**Interactive version:** download or clone the repository and open [`web/index.html`](web/index.html) in a browser. It has the same lectures with live 3D simulations. GitHub shows only its source, so it must be opened from your computer.

## Lectures

**The language of motion**

1. [Rotations as a matrix exponential](lectures/01.md)
2. [Rigid motions, twists and screws](lectures/02.md)
3. [The Lie algebra: calculus on curved spaces](lectures/03.md)
4. [Product of exponentials](lectures/04.md)

**Dynamics**

5. [Newton–Euler for one rigid body](lectures/05.md)
6. [Recursive Newton–Euler: inverse dynamics](lectures/06.md)
7. [Forward dynamics: composite and articulated bodies](lectures/07.md)
8. [Time integration on Lie groups](lectures/08.md)

**Contact and friction**

9. [Contact: unilateral constraints and impulses](lectures/09.md)
10. [Friction: cones, solvers and their trade-offs](lectures/10.md)

**Control**

11. [Control laws from the dynamics algorithms](lectures/11.md)
12. [Optimal control on the manifold and through contact](lectures/12.md)
13. [Capstone: assembling the framework](lectures/13.md)

## Run the code

Needs Python 3.9 or later and NumPy. From this folder:

```sh
pip install numpy
python tests/test_rbd.py              # all checks, about 30 seconds
python examples/quadruped_stand.py    # capstone: a standing quadruped, about 20 seconds
python examples/quadruped_trot.py     # lecture 12: planning through contact, about 3 minutes
```

With Node.js, `python tests/cross_check.py` checks that the simulations on the page agree with the Python code.

## Folders

| Folder | Contents |
|---|---|
| [`lectures/`](lectures) | The lectures, for reading on GitHub (generated) |
| [`rbd/`](rbd) | The simulator: Lie groups, dynamics and their derivatives, contact, held points, links that bend, integration (a variational step included), control, trajectory optimisation |
| [`examples/`](examples), [`tests/`](tests) | The capstone, a trotting quadruped, and the checks |
| [`web/`](web) | The interactive course page |
| [`tool/`](tool) | Lecture sources and the script that builds `lectures/` and `web/index.html` |

To change a lecture, edit `tool/lectures/`, then run `npm install && npm run build` in `tool/`.

Conventions: angular part first, twists `V = (ω, v)` and wrenches `F = (m, f)`, both in the body frame.

The page includes [KaTeX](https://katex.org), under the [MIT license](web/katex/LICENSE.txt).
