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
        self.robustness_metrics = {}
        
        self.load_data()
        self.calculate_metrics()
    
    def load_data(self):
        """Load all phase-specific data files"""
        # Phase names in merged results directly match config names
        self.phases = ["baseline", "errors", "short_io", "transient", "cascading", "delayed_injection", "silent_corruption"]
        
        # Load merged results first (contains all data)
        merged_file = self.results_dir / "test_results.json"
        if merged_file.exists():
            with open(merged_file) as f:
                data = json.load(f)
                if isinstance(data, dict) and "test_results" in data:
                    self.all_results.extend(data["test_results"])
                elif isinstance(data, list):
                    self.all_results.extend(data)
        
        # Also load phase-specific files for reference
        for phase in self.phases:
            phase_file = self.results_dir / f"test_results_{phase}.json"
            if phase_file.exists():
                with open(phase_file) as f:
                    self.phase_data[phase] = json.load(f)
        
        merged_file = self.results_dir / "test_results_merged.json"
        if merged_file.exists():
            with open(merged_file) as f:
                self.merged_results = json.load(f)
        
        if self.findings_file.exists():
            with open(self.findings_file) as f:
                self.findings = json.load(f)
    
def calculate_metrics(self):
        """Calculate robustness metrics from test results"""
        if not self.all_results:
            return
        
        total_tests = len(self.all_results)
        crashes = sum(1 for r in self.all_results if r.get("application_crashed", False))
        silent_failures = sum(1 for r in self.all_results if r.get("silent_failure", False))
        error_reported = sum(1 for r in self.all_results if r.get("error_reported", False))
        
        # Calculate actual data integrity only for tests with hash verification
        # Data integrity is meaningful only when we can compare hashes
        hash_verified_tests = [r for r in self.all_results if r.get("baseline_hash") and r.get("result_hash")]
        if hash_verified_tests:
            data_integrity_verified = sum(1 for r in hash_verified_tests if not r.get("hash_mismatch", False))
            data_integrity_rate = f"{data_integrity_verified/len(hash_verified_tests)*100:.1f}%" if len(hash_verified_tests) > 0 else "0%"
        else:
            data_integrity_verified = 0
            data_integrity_rate = "N/A"
        
        # Operation success rate (all tests where h5dump completed)
        operation_success = sum(1 for r in self.all_results if r.get("data_integrity_ok", False))
        operation_success_rate = f"{operation_success/total_tests*100:.1f}%" if total_tests > 0 else "0%"
        
        self.robustness_metrics = {
            "total_tests": total_tests,
            "crashes": crashes,
            "crash_rate": f"{crashes/total_tests*100:.1f}%" if total_tests > 0 else "0%",
            "silent_failures": silent_failures,
            "silent_failure_rate": f"{silent_failures/total_tests*100:.1f}%" if total_tests > 0 else "0%",
            "data_integrity_verified": data_integrity_verified,
            "hash_verified_tests": len(hash_verified_tests),
            "data_integrity_rate": data_integrity_rate,
            "operation_success": operation_success,
            "operation_success_rate": operation_success_rate,
            "error_reported": error_reported,
            "error_detection_rate": f"{error_reported/total_tests*100:.1f}%" if total_tests > 0 else "0"
        }
    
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
        html += self._generate_actual_robustness_metrics()
        html += self._generate_weaknesses_section()
        html += self._generate_actual_phase_results()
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
        metrics = self.robustness_metrics
        
        # Handle data integrity rate that might be "N/A"
        integrity_rate = metrics.get('data_integrity_rate', 'N/A')
        if integrity_rate != 'N/A':
            integrity_color = 'error' if float(integrity_rate.rstrip('%')) < 95 else 'success'
            integrity_display = f'{integrity_rate} ({metrics.get("data_integrity_verified", 0)}/{metrics.get("hash_verified_tests", 0)} verified)'
        else:
            integrity_color = 'warning'
            integrity_display = 'N/A (no hash verification)'
        
        # Handle crash rate color
        crash_rate = metrics.get('crash_rate', '0%')
        crash_color = 'error' if float(crash_rate.rstrip('%')) > 5 else 'success'
        
        # Handle silent failure rate color
        silent_rate = metrics.get('silent_failure_rate', '0%')
        if float(silent_rate.rstrip('%')) > 10:
            silent_color = 'error'
        elif float(silent_rate.rstrip('%')) > 0:
            silent_color = 'warning'
        else:
            silent_color = 'success'
        
        # Handle error detection rate color
        error_rate = metrics.get('error_detection_rate', '0%')
        error_color = 'warning' if float(error_rate.rstrip('%')) < 90 else 'success'
        
        return f"""
    <h2>Executive Summary</h2>
    <div class="metric">
        <strong>Total Phases:</strong> {total_phases}<br/>
        <strong>Total Tests:</strong> {total_tests}<br/>
        <strong>Crash Rate:</strong> <span class="{crash_color}">{crash_rate}</span><br/>
        <strong>Silent Failure Rate:</strong> <span class="{silent_color}">{silent_rate}</span><br/>
        <strong>Data Integrity:</strong> <span class="{integrity_color}">{integrity_display}</span><br/>
        <strong>Error Detection:</strong> <span class="{error_color}">{error_rate}</span><br/>
        <strong>Test Workflow:</strong> Phase-specific configuration with FUSE mount/unmount cycle<br/>
        <strong>Output Files:</strong> {total_phases} phase-specific JSON files + merged results
    </div>
"""

    def _generate_phase_overview(self):
        """Generate test phases overview header"""
        return """
    <h2>Test Phases Overview</h2>
"""
    
    def _generate_actual_robustness_metrics(self):
        """Generate actual robustness metrics from test results"""
        if not self.robustness_metrics:
            return ""
        
        metrics = self.robustness_metrics
        
        # Calculate FIORE score
        failures_without_info = sum(
            1 for r in self.all_results 
            if r.get("application_crashed", False) and not r.get("error_reported", False)
        )
        fiore_score = failures_without_info / metrics["total_tests"] if metrics["total_tests"] > 0 else 0
        
        return f"""
    <h2>Actual Robustness Metrics</h2>
    <div class="metric">
        <strong>FIORE Score:</strong> {fiore_score:.2f}<br/>
        <strong>Crash Rate:</strong> {metrics['crash_rate']}<br/>
        <strong>Silent Failure Rate:</strong> {metrics['silent_failure_rate']}<br/>
        <strong>Data Integrity Rate:</strong> {metrics['data_integrity_rate']}<br/>
        <strong>Error Detection Rate:</strong> {metrics['error_detection_rate']}
    </div>
"""
    
    def _generate_weaknesses_section(self):
        """Generate critical weaknesses section from actual data"""
        weaknesses = []
        metrics = self.robustness_metrics
        
        crash_rate = float(metrics.get("crash_rate", "0%").rstrip("%"))
        if crash_rate > 5:
            weaknesses.append(f"HIGH CRASH RATE ({crash_rate:.1f}%) - Application is fragile")
        elif crash_rate > 0:
            weaknesses.append(f"Some crashes present ({crash_rate:.1f}%)")
        
        silent_rate = float(metrics.get("silent_failure_rate", "0%").rstrip("%"))
        if silent_rate > 20:
            weaknesses.append(f"SILENT FAILURES ({silent_rate:.1f}%) - Data may be corrupted without warning")
        elif silent_rate > 0:
            weaknesses.append(f"Silent failures detected ({silent_rate:.1f}%)")
        
        if not weaknesses:
            weaknesses.append("No critical issues detected")
        
        weakness_html = ""
        for w in weaknesses:
            if "HIGH" in w or "SILENT" in w:
                weakness_html += f'        <li class="error">{w}</li>\n'
            else:
                weakness_html += f'        <li class="warning">{w}</li>\n'
        
        return f"""
    <h2>Critical Weaknesses</h2>
    <ul>
{weakness_html}    </ul>
"""

    def _generate_actual_phase_results(self):
        """Generate actual results by phase"""
        phase_stats = {}
        
        for result in self.all_results:
            phase = result.get("phase", "unknown")
            
            if phase not in phase_stats:
                phase_stats[phase] = {
                    "total": 0,
                    "crashes": 0,
                    "silent_failures": 0,
                    "data_ok": 0
                }
            
            stats = phase_stats[phase]
            stats["total"] += 1
            if result.get("application_crashed", False):
                stats["crashes"] += 1
            if result.get("silent_failure", False):
                stats["silent_failures"] += 1
            if result.get("data_integrity_ok", False):
                stats["data_ok"] += 1
        
        rows = ""
        for phase in sorted(phase_stats.keys()):
            stats = phase_stats[phase]
            crash_rate = stats["crashes"] / stats["total"] * 100 if stats["total"] > 0 else 0
            data_rate = stats["data_ok"] / stats["total"] * 100 if stats["total"] > 0 else 0
            silent_rate = stats["silent_failures"] / stats["total"] * 100 if stats["total"] > 0 else 0
            
            rows += f"""
        <tr>
            <td>{phase}</td>
            <td>{stats['total']}</td>
            <td>{stats['crashes']}</td>
            <td>{crash_rate:.1f}%</td>
            <td>{stats['data_ok']}/{stats['total']} ({data_rate:.1f}%)</td>
            <td>{stats['silent_failures']} ({silent_rate:.1f}%)</td>
        </tr>"""
        
        return f"""
    <h2>Actual Results by Test Phase</h2>
    <table>
        <tr>
            <th>Phase</th>
            <th>Total Tests</th>
            <th>Crashes</th>
            <th>Crash Rate</th>
            <th>Data Integrity</th>
            <th>Silent Failures</th>
        </tr>{rows}
    </table>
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
            
            # Calculate actual metrics for this phase
            phase_results = [r for r in self.all_results if r.get("phase") == phase]
            crashes = sum(1 for r in phase_results if r.get("application_crashed", False))
            silent = sum(1 for r in phase_results if r.get("silent_failure", False))
            data_ok = sum(1 for r in phase_results if r.get("data_integrity_ok", False))
            crash_rate = crashes / len(phase_results) * 100 if phase_results else 0
            
            html += f"""
    <h3>Phase {self.phases.index(phase) + 1}: {phase.replace('_', ' ').title()}</h3>
    <div class="metric">
        <strong>Tests Executed:</strong> {len(phase_results)}<br/>
        <strong>Config:</strong> config/args_{phase}.json<br/>
        <strong>Description:</strong> {config['description']}<br/>
        <strong>Focus:</strong> {config['focus']}<br/>
        {f"<strong>Test Scenarios:</strong> {config['test_scenarios']}<br/>" if 'test_scenarios' in config else ""}
        {f"<strong>Test Types:</strong> {config.get('test_types', '')}<br/>" if 'test_types' in config else ""}
        {f"<strong>Operations:</strong> {config.get('operations', '')}<br/>" if 'operations' in config else ""}
        {f"<strong>Fault Models:</strong> {config['fault_models']}<br/>" if 'fault_models' in config else ""}
        {f"<strong>Detection:</strong> {config['detection']}<br/>" if 'detection' in config else ""}
        <strong>Output:</strong> test_results_{phase}.json<br/>
        <strong>Actual Results:</strong> {crashes} crashes ({crash_rate:.1f}%), {silent} silent failures, {data_ok}/{len(phase_results)} data integrity OK<br/>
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
        # Analyze actual findings for recommendations
        recommendations = []
        
        metrics = self.robustness_metrics
        crash_rate = float(metrics.get("crash_rate", "0%").rstrip("%"))
        silent_rate = float(metrics.get("silent_failure_rate", "0%").rstrip("%"))
        detection_rate = float(metrics.get("error_detection_rate", "0%").rstrip("%"))
        
        # Check specific error handling issues
        error_handling = self.findings.get("research_questions", {}).get("Q4_working_conditions", {}).get("by_error_type", {})
        
        if crash_rate > 5:
            recommendations.append(f"<strong>Investigate crash handling</strong> - High crash rate ({crash_rate:.1f}%) requires immediate attention")
        
        if silent_rate > 20:
            recommendations.append(f"<strong>Add integrity checks</strong> (checksums, signatures) to detect silent corruption - {silent_rate:.1f}% silent failures detected")
        elif silent_rate > 0:
            recommendations.append("<strong>Add integrity checks</strong> (checksums, signatures) to detect silent corruption")
        
        if detection_rate < 90:
            recommendations.append(f"<strong>Improve error reporting</strong> and diagnostics - Current detection rate only {detection_rate:.1f}%")
        
        # Check specific error codes
        for error_name, stats in error_handling.items():
            if isinstance(stats, dict):
                crash_rate_err = float(stats.get("crash_rate", "0%").rstrip("%"))
                if crash_rate_err > 50:
                    recommendations.append(f"<strong>Implement proper error handling</strong> for {error_name} - {crash_rate_err:.1f}% crash rate")
                
                silent_rate_err = float(stats.get("silent_failure_rate", "0%").rstrip("%"))
                if silent_rate_err > 50:
                    recommendations.append(f"<strong>Fix silent failure handling</strong> for {error_name} - {silent_rate_err:.1f}% silent failures")
        
        # Check short I/O handling
        short_io = self.findings.get("research_questions", {}).get("Q5_short_io", {})
        retry_rate = float(short_io.get("retry_rate", "0%").rstrip("%"))
        if retry_rate < 50:
            recommendations.append("<strong>Implement retry logic</strong> for short read/write operations")
        
        # Add general recommendations if not covered
        if len(recommendations) < 4:
            recommendations.append("<strong>Handle transient errors</strong> (EAGAIN, EINTR) with proper retry-backoff")
            recommendations.append("<strong>Validate data integrity</strong> after all I/O operations")
            recommendations.append("<strong>Consider timeout handling</strong> for high-latency conditions")
        
        rec_list = "\\n".join([f"        <li>{rec}</li>" for rec in recommendations])
        
        generated_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        return f"""
    <h2>Recommendations for Robustness Improvement</h2>
    <ol>
{rec_list}
    </ol>
    
    <footer>
        <p>Generated: {generated_time}</p>
        <p>Workflow Specification: ORCHESTRATION_WORKFLOW.md</p>
        <p>Total Phases: {len(self.phase_data)} (baseline, errors, short_io, transient, cascading, delayed_injection, silent_corruption)</p>
        <p>Total Configurations: {len(self.phase_data)} phase-specific JSON files in config/ directory</p>
        <p>Total Output Files: {len(self.phase_data)} phase-specific results + test_results_merged.json + test_results.json</p>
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