from config.paths import get_test_results_dir, get_merged_results_path
#!/usr/bin/env python3
"""
Sample Test Runner - Demonstrates how to use the testing framework

Run single tests or groups of tests for specific error codes or fault models
"""

import json
import subprocess
import sys
from pathlib import Path
from typing import List, Dict

class SampleTestRunner:
    """Run sample tests to demonstrate framework usage"""
    
    def __init__(self):
        self.results_dir = Path(str(get_test_results_dir()))
        self.workspace = Path(str(get_project_root()))
        
    def list_available_tests(self):
        """List all available test configurations"""
        configs_dir = self.results_dir / "configs"
        
        if not configs_dir.exists():
            print("Configuration directory not found. Run generate_fault_configs.py first.")
            return
        
        configs = list(configs_dir.glob("*.json"))
        
        print("\nAvailable Test Configurations:")
        print("=" * 60)
        
        for config_file in sorted(configs):
            with open(config_file) as f:
                config = json.load(f)
            
            test_id = config.get("test_id", config_file.stem)
            model = config.get("model", "unknown")
            print(f"  {test_id:40} [{model}]")
        
        print(f"\nTotal: {len(configs)} configurations")
    
    def show_sample_tests(self):
        """Show sample tests for each error type"""
        samples = {
            "EIO(5) - I/O Error": {
                "description": "Permanent I/O error - application should handle gracefully",
                "test_id": "error_EIO_read",
                "expected_behavior": "Application should report error or retry with backoff"
            },
            "EAGAIN(11) - Transient": {
                "description": "Temporary resource unavailable - should retry",
                "test_id": "transient_EAGAIN_read_3",
                "expected_behavior": "Application should retry and eventually succeed"
            },
            "Short Read": {
                "description": "Partial read - fewer bytes than requested",
                "test_id": "short_read_1024",
                "expected_behavior": "Application should retry until all data is read"
            },
            "ENOMEM(12) - Out of Memory": {
                "description": "Memory allocation failed",
                "test_id": "error_ENOMEM_write",
                "expected_behavior": "Application should fail gracefully or wait for memory"
            }
        }
        
        print("\nSample Tests by Error Type:")
        print("=" * 80)
        
        for error_type, info in samples.items():
            print(f"\nError Type: {error_type}")
            print(f"  Description: {info['description']}")
            print(f"  Test ID: {info['test_id']}")
            print(f"  Expected: {info['expected_behavior']}")
            print(f"  Run: python3 test_harness.py {info['test_id']}")
    
    def demonstrate_analysis(self):
        """Demonstrate the analysis framework"""
        print("\nAnalysis Framework Demo:")
        print("=" * 60)
        
        code_samples = {
            "Calculate Robustness": """
from analyze_results import TestResultAnalyzer
analyzer = TestResultAnalyzer()
robustness = analyzer.calculate_robustness_metrics()
print(f"FIORE Score: {robustness['fiore_score']}")
print(f"Crash Rate: {robustness['crash_rate']}")
            """,
            
            "Analyze by Error Code": """
analyzer = TestResultAnalyzer()
by_error = analyzer.analyze_by_error_code()
for error, stats in by_error.items():
    print(f"{error}: {stats['crash_rate']} crash rate")
            """,
            
            "Generate Research Findings": """
analyzer = TestResultAnalyzer()
findings = analyzer.generate_research_findings()
print("Critical Weaknesses:")
for weakness in findings['critical_weaknesses']:
    print(f"  - {weakness}")
            """,
            
            "Analyze Short I/O": """
analyzer = TestResultAnalyzer()
short_io = analyzer.analyze_short_io()
print(f"Retry Rate: {short_io['retry_rate']}")
print(f"Data Integrity: {short_io['data_integrity_rate']}")
            """
        }
        
        for sample_name, code in code_samples.items():
            print(f"\n{sample_name}:")
            print(code)
    
    def show_error_reference(self):
        """Show POSIX error reference"""
        errors = [
            (1, "EPERM", "Operation not permitted", "fatal"),
            (4, "EINTR", "Interrupted system call", "transient"),
            (5, "EIO", "Input/output error", "fatal"),
            (9, "EBADF", "Bad file descriptor", "fatal"),
            (11, "EAGAIN", "Resource temporarily unavailable", "transient"),
            (12, "ENOMEM", "Out of memory", "fatal"),
            (13, "EACCES", "Permission denied", "fatal"),
            (14, "EFAULT", "Bad address", "fatal"),
            (16, "EBUSY", "Device or resource busy", "transient"),
            (21, "EISDIR", "Is a directory", "fatal"),
            (22, "EINVAL", "Invalid argument", "fatal"),
            (28, "ENOSPC", "No space left on device", "fatal"),
        ]
        
        print("\nPOSIX Error Codes (man 2 read/write):")
        print("=" * 100)
        print(f"{'Code':<6} {'Name':<12} {'Description':<45} {'Category':<15}")
        print("-" * 100)
        
        for code, name, desc, category in errors:
            print(f"{code:<6} {name:<12} {desc:<45} {category:<15}")
        
        print("\nCategories:")
        print("  - fatal: Error is permanent, operation failed")
        print("  - transient: Error is temporary, should retry")
    
    def show_workflow_example(self):
        """Show example workflow"""
        print("\nComplete Testing Workflow Example:")
        print("=" * 80)
        
        workflow = """
1. SETUP ENVIRONMENT
   $ ./orchestrate_tests.sh setup
   
2. START FUSE FILESYSTEM
   $ ./orchestrate_tests.sh start-fuse
   $ mount | grep fuse_test  # Verify mount
   
3. GENERATE TEST CONFIGURATIONS
   $ ./orchestrate_tests.sh generate-configs
   $ ls /home/anila/test_results/configs/
   
4. RUN TESTS
   Option A - Run all phases:
   $ ./orchestrate_tests.sh run
   
   Option B - Run specific phase:
   $ python3 test_results/test_harness.py baseline
   $ python3 test_results/test_harness.py errors
   $ python3 test_results/test_harness.py short-io
   
5. ANALYZE RESULTS
   $ python3 test_results/analyze_results.py
   $ cat /home/anila/test_results/research_findings.json | python3 -m json.tool
   
6. REVIEW FINDINGS
   Key Metrics to Consider:
   - FIORE score: Overall robustness metric
   - Crash rate by error code: Which errors cause crashes?
   - Silent failure rate: Data integrity risk
   - Short I/O retry rate: Incomplete I/O handling
   
7. WRITE RESEARCH PAPER SECTION
   "Application Robustness Testing"
   
   Our systematic fault injection revealed:
   - FIORE score of X indicates [assessment]
   - [X]% crash rate indicates [robustness level]
   - [X]% silent failure rate indicates [data integrity risk]
   - Application does [not] properly handle short I/O operations
   
   Key Findings:
   [Use critical_weaknesses and strengths from findings.json]
   
   Recommendations:
   [Use recommendations from findings.json]
   
8. STOP FUSE
   $ ./orchestrate_tests.sh stop-fuse
"""
        print(workflow)
    
    def show_paper_section_template(self):
        """Template for research paper section"""
        print("\nResearch Paper Section Template:")
        print("=" * 80)
        
        template = """

## Fault Tolerance Evaluation

### Methodology

We systematically tested the HDF5 application's fault handling using a FUSE-based 
fault injection framework. The framework simulates realistic I/O errors by intercepting
file system calls and injecting configurable faults.

**Test Coverage:**
- Error codes (from POSIX standard): 12 types
- Fault models: 6 types (single, repeated, transient, cascading, short I/O, corruption)
- Test cases: [NUMBER] × [OPERATIONS] = [TOTAL] tests
- Execution time: [TIME] minutes

### Robustness Metrics

We define robustness using the FIORE (Failure-to-Information Ratio) metric:
FIORE = (Crashes without error info) / Total failures

Lower FIORE scores indicate better robustness.

**Results:**

| Metric | Value | Assessment |
|--------|-------|------------|
| FIORE Score | [X.XX] | [Assessment] |
| Crash Rate | [X]% | [Assessment] |
| Silent Failure Rate | [X]% | [Assessment] |
| Data Integrity | [X]% | [Assessment] |
| Error Detection | [X]% | [Assessment] |

### Error-Specific Analysis

**Table: Error Code Handling Assessment**

| Error Code | Type | Tests | Crashes | Detection | Assessment |
|-----------|------|-------|---------|-----------|------------|
| EIO (5) | Fatal | [N] | [N] ([X]%) | [N] ([X]%) | [Assessment] |
| EAGAIN (11) | Transient | [N] | [N] ([X]%) | [N] ([X]%) | [Assessment] |
| EINTR (4) | Transient | [N] | [N] ([X]%) | [N] ([X]%) | [Assessment] |
| ... | ... | ... | ... | ... | ... |

### Short Read/Write Handling

This is critical for data integrity since applications must complete partial I/O:

**Findings:**
- Retry rate for short reads: [X]%
- Retry rate for short writes: [X]%
- Data loss after short I/O: [X] cases out of [TOTAL]
- Assessment: [Assessment of handling quality]

### Critical Weaknesses

The evaluation identified these critical issues:

[List from findings.json critical_weaknesses]

### Strengths

The application demonstrated these positive characteristics:

[List from findings.json strengths]

### Recommendations for Improvement

To improve fault tolerance:

[List from findings.json recommendations]

### Conclusion

[Summarize robustness assessment and implications for production use]

"""
        print(template)
    
    def interactive_demo(self):
        """Interactive demonstration"""
        print("\n" + "=" * 80)
        print("HDF5 FAULT INJECTION TESTING FRAMEWORK - INTERACTIVE DEMO")
        print("=" * 80)
        
        while True:
            print("\nSelect option:")
            print("  1. List available test configurations")
            print("  2. Show sample tests by error type")
            print("  3. Show analysis code examples")
            print("  4. Show POSIX error reference")
            print("  5. Show complete workflow example")
            print("  6. Show research paper section template")
            print("  0. Exit")
            
            choice = input("\nEnter choice (0-6): ").strip()
            
            if choice == "0":
                break
            elif choice == "1":
                self.list_available_tests()
            elif choice == "2":
                self.show_sample_tests()
            elif choice == "3":
                self.demonstrate_analysis()
            elif choice == "4":
                self.show_error_reference()
            elif choice == "5":
                self.show_workflow_example()
            elif choice == "6":
                self.show_paper_section_template()
            else:
                print("Invalid choice. Try again.")

def main():
    runner = SampleTestRunner()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "list":
            runner.list_available_tests()
        elif sys.argv[1] == "samples":
            runner.show_sample_tests()
        elif sys.argv[1] == "analysis":
            runner.demonstrate_analysis()
        elif sys.argv[1] == "errors":
            runner.show_error_reference()
        elif sys.argv[1] == "workflow":
            runner.show_workflow_example()
        elif sys.argv[1] == "paper":
            runner.show_paper_section_template()
        elif sys.argv[1] == "interactive":
            runner.interactive_demo()
        else:
            print(f"Unknown option: {sys.argv[1]}")
            print("Available: list, samples, analysis, errors, workflow, paper, interactive")
    else:
        runner.interactive_demo()

if __name__ == "__main__":
    main()
