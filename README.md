<p>
  <picture>
    <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: light)" srcset="./assets/reno-dawn.png">
    <source media="(prefers-reduced-motion: reduce)" srcset="./assets/reno-dusk.png">
    <source media="(prefers-color-scheme: light)" srcset="./assets/reno-dawn.svg">
    <img src="./assets/reno-dusk.svg" width="100%" alt="Can Uzay · Reno, Nevada. A 13-star constellation above an imagined view of Morrill Hall and Bora Mediterranean.">
  </picture>
</p>

I’m **Can Uzay**. I founded [Orkhon](https://orkhon.ai/), where we build [Usta](https://getusta.com/), an AI manager for independent restaurants. It takes phone reservations at [Bora Mediterranean](https://boramediterranean.com/), the Turkish restaurant I co-own in Reno.

### Selected work

<img align="left" width="48" src="./assets/commerce.png" alt="">

**[Universal Commerce Protocol](https://github.com/Universal-Commerce-Protocol/ucp)**\
I expanded [payment tests](https://github.com/Universal-Commerce-Protocol/conformance/pull/185) and fixed [JSON example validation](https://github.com/Universal-Commerce-Protocol/ucp/pull/1211).

<img align="left" width="48" src="./assets/campus.png" alt="">

**[UNR Simulator](https://github.com/uzay-eth/unrsimulator)** · [Enter campus ↗](https://unrsimulator.com/?play&at=Morrill%20Hall&time=16.8)\
Explore a fan-built Reno campus on foot or by broom.

<img align="left" width="48" src="./assets/stars.png" alt="">

**[Random friend trees](https://github.com/uzay-eth/friend-tree-exponent)** · [Preprint](https://github.com/uzay-eth/friend-tree-exponent/blob/main/paper/friend-tree-exponent.pdf)\
Could the core growth exponent be 17/30? [Check the bounds](https://github.com/uzay-eth/friend-tree-exponent#check-it-yourself).

<img align="left" width="48" src="./assets/proof.png" alt="">

**[Cohl’s Appell F₄ identity](https://github.com/uzay-eth/cohl-f4-identity)** · [Proof](https://github.com/uzay-eth/cohl-f4-identity/blob/main/proof.md)\
A proof via Jacobi polynomials and [six runnable checks](https://github.com/uzay-eth/cohl-f4-identity#how-to-check).

<details>
<summary><strong>What does a restaurant have to do with UCP?</strong></summary>

A kitchen gets two cases of the same ingredient. A supplier recalls one lot. Which case should the kitchen set aside?

I proposed a way to [link recall notices to delivered lots](https://github.com/Universal-Commerce-Protocol/ucp/issues/1236). I also proposed [pack counts and drained weights](https://github.com/Universal-Commerce-Protocol/ucp/issues/1060) so buyers can compare what’s in each case.

</details>

<details>
<summary><strong>Why are those 13 stars connected?</strong></summary>

*Uzay* means *space* in Turkish. The constellation above is a [random friend tree](https://github.com/uzay-eth/friend-tree-exponent).

Start with two connected stars. Pick a star at random (the ring), then one of its neighbors at random (the coral dot). Attach a new star to that neighbor. Repeat.

<p>
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="./assets/constellation-still.svg">
    <img src="./assets/constellation.svg" width="530" alt="Eleven new stars join the first pair, one at a time, to form the tree in the banner.">
  </picture>
</p>

The stars are placed by hand. Run this in Python to reproduce all 12 connections.

```python
from random import Random

rng = Random("Reno NV")
tree = [[1], [0]]
print(0, "—", 1)
for star in range(2, 13):
    pick = rng.randrange(star)
    friend = rng.choice(tree[pick])
    tree[friend].append(star)
    tree.append([friend])
    print(friend, "—", star)
```

</details>

---

[canuzay.com](https://canuzay.com/) · [Writing](https://canuzay.com/#writing) · [Türkçe](https://canuzay.com/tr/) · [Email](mailto:hi@canuzay.com)
