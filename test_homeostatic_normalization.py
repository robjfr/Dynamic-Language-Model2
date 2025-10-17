#!/usr/bin/env python3
"""
Test script to demonstrate homeostatic normalization

This script shows how the new homeostatic normalization prevents
runaway excitatory weight potentiation by capping the total incoming
weight per postsynaptic neuron to target_sum (5.0 nA).

The normalization runs every 10ms and applies multiplicative scaling
across all 7 delay groups to ensure no neuron receives more than the
target total incoming excitation.
"""

import numpy as np
import matplotlib.pyplot as plt

# Simulate the normalization effect
def simulate_normalization_effect():
    """Demonstrate how normalization prevents runaway potentiation"""

    print("=" * 80)
    print("HOMEOSTATIC NORMALIZATION DEMONSTRATION")
    print("=" * 80)

    # Simulate a neuron with incoming weights from 7 delay groups
    target_sum = 5.0  # Target total incoming weight (nA)

    # Example 1: Balanced weights (no normalization needed)
    print("\n📊 Example 1: Balanced weights (below target)")
    weights_per_group = [0.5, 0.4, 0.6, 0.3, 0.5, 0.4, 0.3]  # Total = 3.0
    total = sum(weights_per_group)
    print(f"   Initial weights per delay group: {weights_per_group}")
    print(f"   Total incoming weight: {total:.2f} nA")
    print(f"   Target: {target_sum} nA")

    if total > target_sum:
        scale = target_sum / total
        normalized = [w * scale for w in weights_per_group]
        print(f"   ✅ After normalization (scale={scale:.4f}): {[f'{w:.4f}' for w in normalized]}")
        print(f"   ✅ New total: {sum(normalized):.2f} nA")
    else:
        print(f"   ⚪ No normalization needed (below target)")

    # Example 2: Excessive weights (normalization required)
    print("\n📊 Example 2: Excessive weights (above target - runaway potentiation)")
    weights_per_group = [2.1, 1.8, 2.3, 1.5, 2.0, 1.9, 1.7]  # Total = 13.3
    total = sum(weights_per_group)
    print(f"   Initial weights per delay group: {weights_per_group}")
    print(f"   Total incoming weight: {total:.2f} nA")
    print(f"   Target: {target_sum} nA")
    print(f"   ⚠️  Runaway potentiation detected! Total exceeds target by {total - target_sum:.2f} nA")

    if total > target_sum:
        scale = target_sum / total
        normalized = [w * scale for w in weights_per_group]
        print(f"   ✅ After normalization (scale={scale:.4f}): {[f'{w:.4f}' for w in normalized]}")
        print(f"   ✅ New total: {sum(normalized):.2f} nA (capped at target)")
        print(f"   ✅ All weights scaled proportionally to maintain relative strengths")

    # Example 3: Non-uniform potentiation (common pattern)
    print("\n📊 Example 3: Non-uniform potentiation (realistic scenario)")
    weights_per_group = [0.1, 3.5, 0.2, 4.2, 0.3, 0.1, 0.2]  # Total = 8.6
    total = sum(weights_per_group)
    print(f"   Initial weights per delay group: {weights_per_group}")
    print(f"   Total incoming weight: {total:.2f} nA")
    print(f"   Target: {target_sum} nA")
    print(f"   ⚠️  Non-uniform potentiation! Two delays dominate")

    if total > target_sum:
        scale = target_sum / total
        normalized = [w * scale for w in weights_per_group]
        print(f"   ✅ After normalization (scale={scale:.4f}): {[f'{w:.4f}' for w in normalized]}")
        print(f"   ✅ New total: {sum(normalized):.2f} nA")
        print(f"   ℹ️  Relative pattern preserved (strong delays remain stronger)")

    print("\n" + "=" * 80)
    print("KEY BENEFITS OF HOMEOSTATIC NORMALIZATION")
    print("=" * 80)
    print("""
    1. ✅ Prevents runaway potentiation on specific neurons
    2. ✅ Caps total incoming excitation to target_sum (5.0 nA)
    3. ✅ Maintains relative weight patterns (multiplicative scaling)
    4. ✅ Works across all 7 delay groups simultaneously
    5. ✅ Runs every 10ms to continuously regulate network
    6. ✅ Promotes balanced learning across the network
    7. ✅ Prevents extreme weight concentration seen previously

    WITHOUT normalization:
    - Some neurons accumulate weights up to 20 nA (wmax limit)
    - Creates non-linear patterns with extreme outliers
    - Causes concentration in inhibitory weights
    - Leads to network instability

    WITH normalization:
    - Total incoming weight capped at 5.0 nA per neuron
    - More distributed learning across neurons
    - Better balance between excitation and inhibition
    - More stable network dynamics
    """)

if __name__ == '__main__':
    simulate_normalization_effect()
