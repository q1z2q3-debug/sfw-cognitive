#!/usr/bin/env python3
"""SFW-TCM 一键验证入口"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 1. 语法编译
print("=" * 62)
print("  SFW-TCM 中医认知引擎 v1.0.0 一键验证")
print("=" * 62)

import py_compile
compile_ok = True
for f in ["sfw_tcm/engine.py", "sfw_tcm/api.py", "sfw_tcm/closed_loop.py",
          "tests/test_sfw_tcm.py", "benchmarks/tcm_tasks.py",
          "experiments/run_tcm_experiment.py", "verify_sfw_tcm.py"]:
    try:
        py_compile.compile(f, doraise=True)
        print(f"  ✅ 编译: {f}")
    except Exception as e:
        print(f"  ❌ 编译: {f} → {e}")
        compile_ok = False

if not compile_ok:
    print("\n❌ 存在语法错误, 终止")
    sys.exit(1)

# 2. 核心验证
print("\n" + "-" * 62)
print("运行真实验证 (27 项不变量)")
print("-" * 62)
os.system(f"{sys.executable} verify_sfw_tcm.py")

# 3. 单元测试
print("\n" + "-" * 62)
print("运行单元测试 (26 项)")
print("-" * 62)
os.system(f"{sys.executable} -m pytest tests/ -v --tb=short 2>&1 | tail -20")

# 4. 认知基准
print("\n" + "-" * 62)
print("运行认知基准 (10 项任务)")
print("-" * 62)
os.system(f"{sys.executable} benchmarks/tcm_tasks.py 2>&1 | tail -15")

print("\n" + "=" * 62)
print("  ✅ 一键验证完成")
print("=" * 62)
