#!/usr/bin/env python3
"""SFW-TCM 全部演示总入口"""
import subprocess, sys, os

DEMOS = [
    ("tcm_demo.py",              "总览: 5大场景"),
    ("tcm_formula_demo.py",      "方剂库遍历 + 证型覆盖"),
    ("tcm_quick_diagnose.py",    "快速辨证 (10个内置医案)"),
    ("tcm_perf_bench.py",        "性能基准 (稀疏 vs 稠密)"),
    ("tcm_theory_demo.py",       "理论验证 (3大定理)"),
    ("tcm_safety_demo.py",       "安全红线全量测试"),
    ("tcm_data_expand.py",       "数据扩展规划 (50→365→8980)"),
    ("tcm_physician_consensus.py","多医师辨证共识 (T4)"),
]

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].isdigit():
        idx = int(sys.argv[1]) - 1
        if 0 <= idx < len(DEMOS):
            script, _ = DEMOS[idx]
            subprocess.run([sys.executable, f"examples/{script}"])
        else:
            print("编号越界")
    else:
        print("=" * 62)
        print("  SFW-TCM 演示目录")
        print("=" * 62)
        for i, (script, desc) in enumerate(DEMOS, 1):
            print(f"  {i}. {desc}")
            print(f"     python demo_all.py {i}   # 运行 {script}")
        print(f"\n  a. 运行全部")
        print(f"  用法: python demo_all.py <编号>")
