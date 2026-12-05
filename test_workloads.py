"""
Unit tests for deterministic workload generation and scenarios.
"""

from simulation.workloads import WorkloadGenerator, WorkloadScenario, WorkloadConfig


def test_deterministic_workload_reproducibility():
    """Verifies that identical seed and config produce the exact same operations."""
    cfg1 = WorkloadConfig.for_scenario(WorkloadScenario.SCENARIO_A, seed=12345)
    gen1 = WorkloadGenerator(cfg1)
    ops1 = gen1.generate_operations()

    cfg2 = WorkloadConfig.for_scenario(WorkloadScenario.SCENARIO_A, seed=12345)
    gen2 = WorkloadGenerator(cfg2)
    ops2 = gen2.generate_operations()

    assert len(ops1) == len(ops2)
    for op1, op2 in zip(ops1, ops2):
        assert op1.op_type == op2.op_type
        assert op1.file_path == op2.file_path
        assert op1.payload_size == op2.payload_size
        assert op1.content == op2.content


def test_different_seeds_produce_different_sequences():
    """Verifies that different seeds change operation sequence."""
    cfg1 = WorkloadConfig.for_scenario(WorkloadScenario.SCENARIO_A, seed=100)
    gen1 = WorkloadGenerator(cfg1)
    ops1 = gen1.generate_operations()

    cfg2 = WorkloadConfig.for_scenario(WorkloadScenario.SCENARIO_A, seed=200)
    gen2 = WorkloadGenerator(cfg2)
    ops2 = gen2.generate_operations()

    # Compare paths or types
    ops1_sig = [(o.op_type, o.file_path) for o in ops1]
    ops2_sig = [(o.op_type, o.file_path) for o in ops2]
    assert ops1_sig != ops2_sig


def test_all_scenarios_generate_valid_ops():
    """Checks scenarios A, B, C, D produce expected operation volume."""
    for sc in [WorkloadScenario.SCENARIO_A, WorkloadScenario.SCENARIO_B, WorkloadScenario.SCENARIO_C, WorkloadScenario.SCENARIO_D]:
        cfg = WorkloadConfig.for_scenario(sc, seed=42)
        gen = WorkloadGenerator(cfg)
        ops = gen.generate_operations()
        assert len(ops) == cfg.total_ops
        assert all(op.file_path.startswith("/") for op in ops)
