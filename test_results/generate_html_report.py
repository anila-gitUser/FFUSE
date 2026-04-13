#!/usr/bin/env python3
"""
Generate HTML report from test results - Updated for 7-phase workflow
Matches ORCHESTRATION_WORKFLOW.md specification
"""

import json
import sys
from pathlib import Path
from datetime import datetime

class HTMLReportGenerator:
    """Generate HTML report from test results - 7-phase workflow"""
    
    def __init__(self, results_dir="/home/anila/test_results",
                 findings_file="/home/anila/test_results/research_findings.json"):
        self.results_dir = Path(results_dir)
        self.findings_file = Path(findings_file)
        
        self.phase_data = {}
        self.findings = {}
        self.all_results = []
        self.merged_results = {}
        
        self.load_data()
    
    def load_data(self):
        """Load all phase-specific data files"""
        self.phases = ["baseline", "errors", "short_io", "transient", "cascading", "delayed_injection", "silent_corruption"]
        
        for phase in self.phases:
            phase_file = self.results_dir / f"test_results_{phase}.json"
            if phase_file.exists():
                with open(phase_file) as f:
                    self.phase_data[phase] = json.load(f)
                    if isinstance(self.phase_data[phase], dict) and "test_results" in self.phase_data[phase]:
                        self.all_results.extend(self.phase_data[phase]["test_results"])
                    else:
                        self.all_results.extend(self.phase_data[phase])
        
        merged_file = self.results_dir / "test_results_merged.json"
        if merged_file.exists():
            with open(merged_file) as f:
                self.merged_results = json.load(f)
        
        if self.findings_file.exists():
            with open(self.findings_file) as f:
                self.findings = json.load(f)
    
    def generate_html(self):
        """Generate HTML report matching ORCHESTRATION_WORKFLOW.md specification"""
        html = """<!DOCTYPE html>
<html>
<head>
    <title>HDF5 Fault Injection Testing Report</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background-color: #f9f9f9; }
        h1 { color: #333; border-bottom: 3px solid #007acc; padding-bottom: 10px; }
        h2 { color: #666; margin-top: 30px; border-bottom: 2px solid #ccc; }
        h3 { color: #555; margin-top: 20px; }
        .metric { margin: 10px 0; padding: 15px; background: #fff; border-left: 4px solid #007acc; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .success { color: green; font-weight: bold; }
        .warning { color: orange; font-weight: bold; }
        .error { color: red; font-weight: bold; }
        table { border-collapse: collapse; width: 100%; margin: 20px 0; background: #fff; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        th, td { border: 1px solid #ddd; padding: 12px; text-align: left; }
        th { background-color: #007acc; color: white; }
        tr:nth-child(even) { background-color: #f8f8f8; }
        ul { margin: 10px 0; padding-left: 20px; }
        li { margin: 5px 0; }
        .status-pass { color: #28a745; }
        .status-fail { color: #dc3545; }
        .status-warn { color: #ffc107; }
        footer { margin-top: 50px; padding-top: 20px; border-top: 1px solid #ccc; color: #666; font-size: 12px; }
        .phase-config { background: #f0f0f0; padding: 10px; border-radius: 5px; font-size: 14px; }
    </style>
</head>
<body>
    <h1>HDF5 Fault Injection Testing Report</h1>
"""

        html += self._generate_executive_summary()
        html += self._generate_phase_overview()
        html += self._generate_phase_detail_sections()
        html += self._generate_expected_test_counts()
        html += self._generate_merged_results_structure()
        html += self._generate_robustness_metrics_table()
        html += self._generate_vulnerability_assessment()
        html += self._generate_fault_injection_models_table()
        html += self._generate_recommendations()
        html += "</body>\n</html>"
        
        return html
    
    def _generate_executive_summary(self):
        """Generate executive summary section"""
        total_tests = len(self.all_results)
        total_phases = len(self.phase_data)
        
        return f"""
    <h2>Executive Summary</h2>
    <div class="metric">
        <strong>Total Phases:</strong> {total_phases}<br/>
        <strong>Total Tests:</strong> {total_tests} (approximately 120-480 based on iterations)<br/>
        <strong>Test Workflow:</strong> Phase-specific configuration with FUSE mount/unmount cycle<br/>
        <strong>Output Files:</strong> {total_phases} phase-specific JSON files + merged results
    </div>
"""

    def _generate_phase_overview(self):
        """Generate test phases overview header"""
        return """
    <h2>Test Phases Overview</h2>
"""

    def _generate_phase_detail_sections(self):
        """Generate detailed sections for each phase"""
        phase_configs = {
            "baseline": {
                "description": "No fault injection - establish normal operation baseline",
                "focus": "Create baseline file, establish reference hash",
                "key_metrics": "Success rate should be 100% with 0% crash rate"
            },
            "errors": {
                "description": "10% error rate with dynamic error codes (EIO, EAGAIN, EINTR, ENOMEM, ENOSPC)",
                "focus": "Error handling for individual fault scenarios",
                "test_types": "Read, Write (5 error codes × 2 operations = 10 tests)",
                "fault_models": "Permanent Write Failure, Permanent Read Failure",
                "key_metrics": "Crash rate per error code, error detection rate, data preservation"
            },
            "short_io": {
                "description": "Partial I/O simulation - return fewer bytes than requested",
                "focus": "Partial I/O handling and retry logic",
                "test_scenarios": "Short by 512, 1024, 2048, 3072 bytes",
                "operations": "Read, Write (4 variants × 2 operations = 8 tests)",
                "fault_models": "Short Write (xmp_write:680-699), Short Read (xmp_read:592-610)",
                "key_metrics": "Retry success rate, data loss detection, completion time"
            },
            "transient": {
                "description": "15% transient errors (fail then succeed)",
                "focus": "Retry loop correctness and recovery logic",
                "error_types": "EAGAIN (11), EINTR (4)",
                "retry_scenarios": "1, 3, 5 failures before success",
                "fault_models": "Transient Write Error Rate (xmp_write:652-658), Transient Read Error Rate (xmp_read:582-590)",
                "key_metrics": "Retry count accuracy, recovery success after transient faults, timeout behavior"
            },
            "cascading": {
                "description": "Multiple fault modes combined - delay(5ms) + fail_rate(15%) + transient(8%) + drop_writes(1) + silent_corruption(true)",
                "focus": "Combined fault mode handling and stress testing",
                "scenarios": "Rapid sequential operations, Mixed error codes in sequence, Combined fault configuration",
                "fault_models": "All fault models combined (delay, fail_rate, transient, drop_writes, silent_corruption)",
                "key_metrics": "FIORE score, robustness under stress"
            },
            "delayed_injection": {
                "description": "50ms delay + 8% fail rate + 12% transient errors",
                "focus": "Timeout handling, retry logic, throughput degradation under high latency",
                "test_scenarios": "Short timeout (5s), Medium timeout (10s), Long timeout (30s), Stress test",
                "fault_models": "High Latency + Fault Injection (maybe_delay 50ms per operation)",
                "key_metrics": "Timeout handling effectiveness, retry logic under latency, throughput degradation"
            },
            "silent_corruption": {
                "description": "2ms delay + no error reporting + silent data corruption",
                "focus": "Checksum validation and data integrity checks",
                "operations": "Read, Write, Mixed",
                "fault_models": "HDF5 Silent Corruption (xmp_write:667-678) - 5% chance of corruption with 4 bytes at random offset (100-1100)",
                "detection": "Hash comparison against baseline",
                "key_metrics": "Corruption detection rate, checksum validation effectiveness"
            }
        }
        
        html = ""
        for phase, config in phase_configs.items():
            test_count = len(self.phase_data.get(phase, []))
            if isinstance(self.phase_data.get(phase), dict) and "test_results" in self.phase_data[phase]:
                test_count = len(self.phase_data[phase]["test_results"])
            
            html += f"""
    <h3>Phase {self.phases.index(phase) + 1}: {phase.replace('_', ' ').title()}</h3>
    <div class="metric">
        <strong>Config:</strong> config/args_{phase}.json<br/>
        <strong>Description:</strong> {config['description']}<br/>
        <strong>Focus:</strong> {config['focus']}<br/>
        {f"<strong>Test Scenarios:</strong> {config['test_scenarios']}<br/>" if 'test_scenarios' in config else ""}
        {f"<strong>Test Types:</strong> {config.get('test_types', '')}<br/>" if 'test_types' in config else ""}
        {f"<strong>Operations:</strong> {config.get('operations', '')}<br/>" if 'operations' in config else ""}
        {f"<strong>Fault Models:</strong> {config['fault_models']}<br/>" if 'fault_models' in config else ""}
        {f"<strong>Detection:</strong> {config['detection']}<br/>" if 'detection' in config else ""}
        <strong>Output:</strong> test_results_{phase}.json<br/>
        <strong>Key Metrics:</strong> {config['key_metrics']}
    </div>
"""
        return html

    def _generate_expected_test_counts(self):
        """Generate expected test counts by phase table"""
        test_counts = [
            ["baseline", "Baseline file creation, Normal I/O operations", "1-10 tests", "Establish reference metrics"],
            ["errors", "EIO, EAGAIN, EINTR, ENOMEM, ENOSPC × Read+Write", "10 tests (5×2)", "Error code handling"],
            ["short_io", "512, 1024, 2048, 3072 bytes short × Read+Write", "8 tests (4×2)", "Partial I/O retry logic"],
            ["transient", "EAGAIN, EINTR × 1,3,5 retry scenarios", "6 tests (2×3)", "Recovery testing"],
            ["cascading", "Rapid operations, Error sequences, Combined config", "3-10 tests", "Stress testing"],
            ["delayed_injection", "5s, 10s, 30s timeouts + stress test", "4 tests", "Timeout and latency"],
            ["silent_corruption", "Read, Write, Mixed operations with corruption", "3 tests", "Data integrity checks"]
        ]
        
        rows = ""
        for phase, test_types, expected, focus in test_counts:
            rows += f"""
        <tr>
            <td>{phase}</td>
            <td>{test_types}</td>
            <td>{expected}</td>
            <td>{focus}</td>
        </tr>"""
        
        return f"""
    <h2>Expected Test Counts by Phase</h2>
    <table>
        <tr>
            <th>Phase</th>
            <th>Test Types</th>
            <th>Expected Tests</th>
            <th>Focus Area</th>
        </tr>{rows}
    </table>
"""

    def _generate_merged_results_structure(self):
        """Generate merged results structure description"""
        return """
    <h2>Merged Results Structure</h2>
    <div class="metric">
        <strong>test_results_merged.json</strong> - All phases combined with metadata:<br/>
        <br/>
        &nbsp;&nbsp;metadata:<br/>
        &nbsp;&nbsp;&nbsp;&nbsp;total_phases: 7<br/>
        &nbsp;&nbsp;&nbsp;&nbsp;phases_tested: ["baseline", "errors", "short_io", "transient", "cascading", "delayed_injection", "silent_corruption"]<br/>
        &nbsp;&nbsp;&nbsp;&nbsp;total_tests: [actual count]<br/>
        &nbsp;&nbsp;&nbsp;&nbsp;phase_statistics: { phase: { total: count }, ... }<br/>
        <br/>
        &nbsp;&nbsp;test_results: [ { test_id, phase, ... }, ... ]
    </div>
"""

    def _generate_robustness_metrics_table(self):
        """Generate robustness metrics definitions table"""
        metrics = [
            ["FIORE Score", "Failure-to-Information Ratio: (Crashes + Silent Failures) / Total Tests", "< 0.2 (Excellent), 0.2-0.5 (Good), > 0.5 (Poor)"],
            ["Crash Rate", "Percentage of tests causing application crash", "< 5% (acceptable), < 2% (good)"],
            ["Silent Failure Rate", "Percentage of errors not reported to user", "0% (critical for safety)"],
            ["Error Detection Rate", "Percentage of errors properly detected and reported", "> 90% (good), 100% (excellent)"],
            ["Data Integrity Rate", "Percentage of tests preserving data correctly", "> 95% (acceptable), 100% (excellent)"]
        ]
        
        rows = ""
        for metric, definition, target in metrics:
            rows += f"""
        <tr>
            <td>{metric}</td>
            <td>{definition}</td>
            <td>{target}</td>
        </tr>"""
        
        return f"""
    <h2>Robustness Metrics</h2>
    <table>
        <tr>
            <th>Metric</th>
            <th>Definition</th>
            <th>Target</th>
        </tr>{rows}
    </table>
"""

    def _generate_vulnerability_assessment(self):
        """Generate vulnerability assessment by phase"""
        return """
    <h2>Vulnerability Assessment by Phase</h2>
    <div class="metric">
        <strong>Phase 1 (Baseline):</strong> Should show 0% crash rate, 100% success rate - validates normal operation<br/>
        <br/>
        <strong>Phase 2 (Errors):</strong> Tests if app detects and handles EIO (5), EAGAIN (11), EINTR (4), ENOMEM (12), ENOSPC (28)<br/>
        <br/>
        <strong>Phase 3 (Short I/O):</strong> Tests if app retries after incomplete read/write operations<br/>
        <br/>
        <strong>Phase 4 (Transient):</strong> Tests retry logic - should retry EAGAIN/EINTR errors<br/>
        <br/>
        <strong>Phase 5 (Cascading):</strong> Stress test - find breaking point under combined faults<br/>
        <br/>
        <strong>Phase 6 (Delayed Injection):</strong> Tests timeout handling and retry logic under 50ms latency<br/>
        <br/>
        <strong>Phase 7 (Silent Corruption):</strong> Tests if app detects data corruption via checksums
    </div>
"""

    def _generate_fault_injection_models_table(self):
        """Generate fault injection models summary table"""
        fault_models = [
            ["Delay", "xmp_read:569-572, xmp_write:638-642", "fi_delay_ms"],
            ["Permanent Error", "xmp_read:575-580, xmp_write:644-650", "fi_permanent_write + fi_error_code"],
            ["Transient Error", "xmp_read:582-590, xmp_write:652-658", "fi_transient_write_error_rate"],
            ["Drop Writes", "xmp_write:660-665", "fi_drop_writes"],
            ["Silent Corruption", "xmp_write:667-678", "fi_silent_corruption"],
            ["Short I/O", "xmp_read:592-610, xmp_write:680-699", "fi_short_read_bytes, fi_short_write_bytes"]
        ]
        
        rows = ""
        for fault_type, location, config_param in fault_models:
            rows += f"""
        <tr>
            <td>{fault_type}</td>
            <td>{location}</td>
            <td>{config_param}</td>
        </tr>"""
        
        return f"""
    <h2>Fault Injection Model Summary</h2>
    <table>
        <tr>
            <th>Fault Type</th>
            <th>Location (C code)</th>
            <th>Config Parameter</th>
        </tr>{rows}
    </table>
"""

    def _generate_recommendations(self):
        """Generate recommendations section based on 7-phase workflow"""
        return """
    <h2>Recommendations for Robustness Improvement</h2>
    <ol>
        <li><strong>Implement retry logic</strong> for short read/write operations</li>
        <li><strong>Add integrity checks</strong> (checksums, signatures) to detect silent corruption</li>
        <li><strong>Improve error reporting</strong> and diagnostics for all error codes</li>
        <li><strong>Handle transient errors</strong> (EAGAIN, EINTR) with proper retry-backoff</li>
        <li><strong>Validate data integrity</strong> after all I/O operations</li>
        <li><strong>Consider timeout handling</strong> for high-latency conditions</li>
    </ol>
    
    <footer>
        <p>Workflow Specification: ORCHESTRATION_WORKFLOW.md</p>
        <p>Total Phases: 7 (baseline, errors, short_io, transient, cascading, delayed_injection, silent_corruption)</p>
        <p>Total Configurations: 7 phase-specific JSON files in config/ directory</p>
        <p>Total Output Files: 7 phase-specific results + test_results_merged.json + test_results.json</p>
    </footer>
"""
    
    def save_report(self, output_file="/home/anila/test_results/report.html"):
        """Save HTML report to file"""
        html = self.generate_html()
        
        with open(output_file, 'w') as f:
            f.write(html)
        
        print(f"HTML report saved to: {output_file}")
        return True

def main():
    """Main entry point"""
    generator = HTMLReportGenerator()
    
    if len(sys.argv) > 1:
        output_file = sys.argv[1]
    else:
        output_file = "/home/anila/test_results/report.html"
    
    generator.save_report(output_file)

if __name__ == "__main__":
    main()