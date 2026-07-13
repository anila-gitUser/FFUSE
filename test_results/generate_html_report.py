#!/usr/bin/env python3
"""
Generate HTML report from test results - Updated for 7-phase workflow with LAMMPS + ResNet-50
Matches ORCHESTRATION_WORKFLOW.md specification
Supports multiple workload types (LAMMPS, ResNet-50) - HDF5 and IOR tests disabled
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from config.paths import get_test_results_dir, get_merged_results_path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from graph_scripts.data_loader import get_fiore_stats


class HTMLReportGenerator:
    """Generate HTML report from test results - 7-phase workflow with multi-workload support (LAMMPS, ResNet-50)"""
    
    def __init__(self, results_dir=str(get_test_results_dir()),
                 findings_file=str(get_test_results_dir() / "research_findings.json")):
        self.results_dir = Path(results_dir)
        self.findings_file = Path(findings_file)
        
        self.phase_data = {}
        self.findings = {}
        self.all_results = []
        self.merged_results = {}
        self.robustness_metrics = {}
        self.metrics_by_workload = {}
        
        self.load_data()
        self.calculate_metrics()
        self.calculate_metrics_by_workload()
    
    def load_data(self):
        """Load all phase-specific data files"""
        # Phase names in merged results directly match config names
        self.phases = ["baseline", "errors", "short_io", "transient", "cascading", "delayed_injection", "silent_corruption"]
        
        # Load merged results first (contains all data)
        merged_file = self.results_dir / "test_results_merged.json"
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
        
        # Calculate data integrity from hash verification if available, otherwise from data_integrity_ok flag
        hash_verified_tests = [r for r in self.all_results if r.get("baseline_hash") and r.get("result_hash")]
        if hash_verified_tests:
            data_integrity_verified = sum(1 for r in hash_verified_tests if not r.get("hash_mismatch", False))
            data_integrity_rate = f"{data_integrity_verified/len(hash_verified_tests)*100:.1f}%" if len(hash_verified_tests) > 0 else "0%"
            data_integrity_method = "hash-based"
        else:
            # Fall back to data_integrity_ok flag when hash verification is not available
            data_integrity_verified = sum(1 for r in self.all_results if r.get("data_integrity_ok", False))
            data_integrity_rate = f"{data_integrity_verified/total_tests*100:.1f}%" if total_tests > 0 else "0%"
            data_integrity_method = "operation-based"
        
        # Operation success rate (all tests where h5dump completed)
        operation_success = data_integrity_verified
        operation_success_rate = data_integrity_rate
        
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
    
    def calculate_metrics_by_workload(self):
        """Calculate metrics broken down by workload type (LAMMPS, ResNet-50)"""
        self.metrics_by_workload = {}
        
        # Get all unique workload types
        workload_types = set(r.get("workload_type", "unknown") for r in self.all_results)
        
        for workload_type in workload_types:
            workload_results = [r for r in self.all_results 
                               if r.get("workload_type") == workload_type]
            
            if not workload_results:
                continue
            
            total = len(workload_results)
            crashes = sum(1 for r in workload_results if r.get("application_crashed", False))
            silent_failures = sum(1 for r in workload_results if r.get("silent_failure", False))
            error_reported = sum(1 for r in workload_results if r.get("error_reported", False))
            data_ok = sum(1 for r in workload_results if r.get("data_integrity_ok", False))
            
            fiore_stats = get_fiore_stats({"test_results": self.all_results}, workload_type)
            fiore_score = fiore_stats["fiore_score"]
            fiore_failures = fiore_stats["failures_without_info"]
            fiore_ci_low = fiore_stats["ci_lower"]
            fiore_ci_high = fiore_stats["ci_upper"]
            
            self.metrics_by_workload[workload_type] = {
                "total_tests": total,
                "crashes": crashes,
                "crash_rate": f"{crashes/total*100:.1f}%" if total > 0 else "0%",
                "silent_failures": silent_failures,
                "silent_failure_rate": f"{silent_failures/total*100:.1f}%" if total > 0 else "0%",
                "error_detection_rate": f"{error_reported/total*100:.1f}%" if total > 0 else "0%",
                "data_integrity_ok": data_ok,
                "data_integrity_rate": f"{data_ok/total*100:.1f}%" if total > 0 else "0%",
                "fiore_score": fiore_score,
                "fiore_failures": fiore_failures,
                "fiore_ci_low": fiore_ci_low,
                "fiore_ci_high": fiore_ci_high,
            }
    
    def _get_phase_stats_by_workload(self, phase_name):
        """Get test statistics for a phase, broken down by workload"""
        phase_results = [r for r in self.all_results if r.get("phase") == phase_name]
        
        stats = {}
        workload_types = set(r.get("workload_type", "unknown") for r in phase_results)
        
        for workload in workload_types:
            workload_phase_results = [r for r in phase_results if r.get("workload_type") == workload]
            stats[workload] = {
                "total": len(workload_phase_results),
                "passed": len([r for r in workload_phase_results 
                              if not r.get("application_crashed", False)]),
                "crashes": len([r for r in workload_phase_results 
                               if r.get("application_crashed", False)])
            }
        
        return stats
    
    def _generate_workload_comparison(self):
        """Generate comparison table: HDF5 vs IOR resilience"""
        # DISABLED: IOR tests removed, skip workload comparison
        return ""
        
        # if not self.metrics_by_workload or len(self.metrics_by_workload) < 2:
        #     return ""
        
        # html = """
        # <h2>Workload Comparison: HDF5 vs IOR Resilience</h2>
        # <p><strong>Direct comparison of HPC-style (HDF5) versus POSIX-level (IOR) I/O resilience.</strong>
        # HDF5 represents library-level I/O abstractions; IOR exercises raw POSIX syscalls. 
        # Differences reveal how workload type affects fault tolerance.</p>
        # <table>
        #     <tr>
        #         <th>Metric</th>
        # """
        
        # # Add column headers for each workload
        # for workload in sorted(self.metrics_by_workload.keys()):
        #     html += f"            <th>{workload.upper()}</th>\n"
        
        # html += "        </tr>\n"
        
        # # Crash rate row
        # html += "        <tr><td><strong>Crash Rate</strong></td>\n"
        # for workload in sorted(self.metrics_by_workload.keys()):
        #     rate = self.metrics_by_workload[workload].get("crash_rate", "N/A")
        #     html += f"            <td>{rate}</td>\n"
        # html += "        </tr>\n"
        
        # # Silent failure rate row
        # html += "        <tr><td><strong>Silent Failure Rate</strong></td>\n"
        # for workload in sorted(self.metrics_by_workload.keys()):
        #     rate = self.metrics_by_workload[workload].get("silent_failure_rate", "N/A")
        #     html += f"            <td>{rate}</td>\n"
        # html += "        </tr>\n"
        
        # # Error detection rate row
        # html += "        <tr><td><strong>Error Detection Rate</strong></td>\n"
        # for workload in sorted(self.metrics_by_workload.keys()):
        #     rate = self.metrics_by_workload[workload].get("error_detection_rate", "N/A")
        #     html += f"            <td>{rate}</td>\n"
        # html += "        </tr>\n"
        
        # # Data integrity rate row
        # html += "        <tr><td><strong>Data Integrity Rate</strong></td>\n"
        # for workload in sorted(self.metrics_by_workload.keys()):
        #     rate = self.metrics_by_workload[workload].get("data_integrity_rate", "N/A")
        #     html += f"            <td>{rate}</td>\n"
        # html += "        </tr>\n"
        
        # # Total tests row
        # html += "        <tr><td><strong>Total Tests</strong></td>\\n"
        # for workload in sorted(self.metrics_by_workload.keys()):
        #     total = self.metrics_by_workload[workload].get("total_tests", "0")
        #     html += f"            <td>{total}</td>\\n"
        # html += "        </tr>\\n"
        
        # html += """    </table>
        #   <p><strong>Interpretation:</strong></p>
        #   <ul>
        #       <li><strong>HDF5:</strong> Library-level I/O with buffering and error recovery. Tests file format resilience.</li>
        #       <li><strong>IOR:</strong> Low-level POSIX read/write syscalls. Tests application-level error handling.</li>
        #       <li><strong>LAMMPS:</strong> Real HPC application (MPI-parallel molecular dynamics). Tests HDF5 checkpoint fault tolerance under scientific workload.</li>
        #       <li><strong>Differences:</strong> Indicate different fault tolerance strategies. HDF5 may mask low-level errors; IOR exposes them directly; LAMMPS tests checkpoint/restart resilience.</li>
        #   </ul>
        # """
        
        # return html
    
    def generate_html(self):
        """Generate HTML report matching ORCHESTRATION_WORKFLOW.md specification"""
        html = """<!DOCTYPE html>
                    <html>
                    <head>
                        <title>LAMMPS + ResNet-50 Fault Injection Testing Report</title>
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
.workload-label { display: inline-block; padding: 2px 6px; border-radius: 3px; font-size: 11px; margin-right: 5px; }
.workload-lammps { background-color: #fff3e0; color: #e65100; }
                               .workload-resnet50 { background-color: #e8f5e9; color: #2e7d32; }
                        </style>
                    </head>
                    <body>
                        <h1>LAMMPS + ResNet-50 Fault Injection Testing Report</h1>
                    """

        html += self._generate_executive_summary()
        html += self._generate_workload_comparison()
        html += self._generate_phase_overview()
        html += self._generate_actual_robustness_metrics()
        html += self._generate_weaknesses_section()
        html += self._generate_actual_phase_results()
        html += self._generate_silent_corruption_analysis()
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
        
        # Workload summary (filter out ior and hdf5)
        workload_summary = ""
        for workload, stats in sorted(self.metrics_by_workload.items()):
            if workload not in ["ior", "hdf5"]:  # Filter out IOR and HDF5 from summary
                fiore_score = stats.get("fiore_score", 0)
                workload_summary += f"<br/><strong>{workload.upper()}:</strong> {stats['total_tests']} tests, "
                workload_summary += f"Crash Rate: {stats['crash_rate']}, Silent Failure Rate: {stats['silent_failure_rate']}, "
                workload_summary += f"FIORE Score: {fiore_score:.2f}"
        
        # Handle data integrity rate that might be "N/A"
        integrity_rate = metrics.get('data_integrity_rate', 'N/A')
        if integrity_rate != 'N/A':
            integrity_color = 'error' if float(integrity_rate.rstrip('%')) < 95 else 'success'
            if metrics.get('hash_verified_tests', 0) > 0:
                integrity_display = f'{integrity_rate} ({metrics.get("data_integrity_verified", 0)}/{total_tests} hash-verified)'
            else:
                integrity_display = f'{integrity_rate} ({metrics.get("data_integrity_verified", 0)}/{total_tests} operation-based)'
        else:
            integrity_color = 'warning'
            integrity_display = 'N/A (no data available)'
        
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
        <strong>Workloads Tested:</strong> {', '.join(sorted(list(k for k in self.metrics_by_workload.keys() if k != 'ior'))).upper()}{workload_summary}<br/>
        <strong>Crash Rate:</strong> <span class="{crash_color}">{crash_rate}</span><br/>
        <strong>Silent Failure Rate:</strong> <span class="{silent_color}">{silent_rate}</span><br/>
        <strong>Data Integrity:</strong> <span class="{integrity_color}">{integrity_display}</span><br/>
        <strong>Error Detection:</strong> <span class="{error_color}">{error_rate}</span><br/>
        <strong>Test Workflow:</strong> Phase-specific configuration with FUSE mount/unmount cycle<br/>
        <strong>Output Files:</strong> {total_phases} phase-specific JSON files + merged results
    </div>
"""

    def _generate_phase_overview(self):
        """Generate test phases overview header with workload breakdown"""
        html = """
    <h2>Test Phases Overview</h2>
    <p>Each phase tests LAMMPS (HPC application) and ResNet-50 (AI workload) under the same fault conditions.</p>
"""
        
        # Add per-phase workload summary
        for phase in self.phases:
            stats = self._get_phase_stats_by_workload(phase)
            if stats:
                html += f"    <p><strong>{phase.upper()}:</strong> "
                phase_details = []
                for workload in sorted(stats.keys()):
                    w_stats = stats[workload]
                    phase_details.append(f"{workload.upper()} ({w_stats['passed']}/{w_stats['total']} passed)")
                html += " | ".join(phase_details) + "</p>\n"
        
        return html
    
    def _generate_actual_robustness_metrics(self):
        """Generate actual robustness metrics from test results"""
        if not self.robustness_metrics:
            return ""
        
        metrics = self.robustness_metrics
        
        # Build per-workload metrics table
        per_workload_rows = ""
        # Column headers: Workload | Total | Crash Rate | Silent Failure | Data Integrity | Error Detection | FIORE
        for workload, stats in sorted(self.metrics_by_workload.items()):
            # Skip IOR/HDF5 if present
            if workload in ["ior", "hdf5"]:
                continue
            total = stats.get("total_tests", 0)
            crash_rate = stats.get("crash_rate", "N/A")
            silent_rate = stats.get("silent_failure_rate", "N/A")
            data_rate = stats.get("data_integrity_rate", "N/A")
            error_det = stats.get("error_detection_rate", "N/A")
            fiore_failures = stats.get("fiore_failures", 0)
            fiore_score = stats.get("fiore_score", 0.0)
            fiore_ci_low = stats.get("fiore_ci_low", 0.0)
            fiore_ci_high = stats.get("fiore_ci_high", 0.0)
            per_workload_rows += (
                f"        <tr>"
                f"<td>{workload.upper()}</td>"
                f"<td>{total}</td>"
                f"<td>{crash_rate}</td>"
                f"<td>{silent_rate}</td>"
                f"<td>{data_rate}</td>"
                f"<td>{error_det}</td>"
                f"<td>{fiore_failures}/{total}</td>"
                f"<td>{fiore_score:.3f}</td>"
                f"<td>[{fiore_ci_low:.3f}, {fiore_ci_high:.3f}]</td>"
                f"</tr>\n"
            )

        # Overall metrics for reference
        overall_crash = metrics.get('crash_rate', 'N/A')
        overall_silent = metrics.get('silent_failure_rate', 'N/A')
        overall_data = metrics.get('data_integrity_rate', 'N/A')
        overall_error_det = metrics.get('error_detection_rate', 'N/A')

        return f"""
    <h2>Actual Robustness Metrics</h2>
    <div class="metric">
        <p><strong>Overall</strong>: Crash Rate: {overall_crash} | Silent Failure Rate: {overall_silent} | Data Integrity: {overall_data} | Error Detection: {overall_error_det}</p>
        <h3>Per-Workload Metrics</h3>
        <table>
            <tr>
                <th>Workload</th>
                <th>Total Tests</th>
                <th>Crash Rate</th>
                <th>Silent Failure Rate</th>
                <th>Data Integrity Rate</th>
                <th>Error Detection Rate</th>
                <th>Unreported Failures</th>
                <th>FIORE Score</th>
                <th>95% Wilson CI</th>
            </tr>
{per_workload_rows}        </table>
        <p><em>FIORE Score = (crashes without error reporting) / (total tests). Lower is better. Wilson intervals are shown for the proportion estimate.</em></p>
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
        
        # Check for workload-specific issues
        if self.metrics_by_workload:
            for workload, stats in self.metrics_by_workload.items():
                w_crash = float(stats.get("crash_rate", "0%").rstrip("%"))
                if w_crash > crash_rate + 5:
                    weaknesses.append(f"{workload.upper()} is MORE FRAGILE than others ({w_crash:.1f}% crash rate)")
        
        if not weaknesses:
            weaknesses.append("No critical issues detected")
        
        weakness_html = ""
        for w in weaknesses:
            if "HIGH" in w or "SILENT" in w or "MORE FRAGILE" in w:
                weakness_html += f'        <li class="error">{w}</li>\n'
            else:
                weakness_html += f'        <li class="warning">{w}</li>\n'
        
        return f"""
    <h2>Critical Weaknesses</h2>
    <ul>
{weakness_html}    </ul>
"""

    def _generate_actual_phase_results(self):
        """Generate actual results by phase - NOW SUPPORTS MULTIPLE WORKLOADS WITH FIORE SCORE"""
        # Group results by phase AND workload
        phase_workload_stats = {}
        
        for result in self.all_results:
            phase = result.get("phase", "unknown")
            workload = result.get("workload_type", "unknown")
            
            if phase not in phase_workload_stats:
                phase_workload_stats[phase] = {}
            
            if workload not in phase_workload_stats[phase]:
                phase_workload_stats[phase][workload] = {
                    "total": 0,
                    "crashes": 0,
                    "silent_failures": 0,
                    "data_ok": 0,
                    "hash_mismatches": 0
                }
            
            stats = phase_workload_stats[phase][workload]
            stats["total"] += 1
            if result.get("application_crashed", False):
                stats["crashes"] += 1
            if result.get("silent_failure", False):
                stats["silent_failures"] += 1
            if result.get("data_integrity_ok", False):
                stats["data_ok"] += 1
            if result.get("hash_mismatch", False):
                stats["hash_mismatches"] += 1
        
        rows = ""
        for phase in sorted(phase_workload_stats.keys()):
            workloads = phase_workload_stats[phase]
            
            # Calculate aggregate row total
            total_tests = sum(w["total"] for w in workloads.values())
            total_crashes = sum(w["crashes"] for w in workloads.values())
            total_data_ok = sum(w["data_ok"] for w in workloads.values())
            total_silent = sum(w["silent_failures"] for w in workloads.values())
            
            aggregate_crash_rate = total_crashes / total_tests * 100 if total_tests > 0 else 0
            aggregate_data_rate = total_data_ok / total_tests * 100 if total_tests > 0 else 0
            aggregate_silent_rate = total_silent / total_tests * 100 if total_tests > 0 else 0
            
            # Get all workload types (lammps, resnet50) - filter out hdf5 and ior
            workload_types = sorted([k for k in workloads.keys() if k not in ["ior", "hdf5"]])
            workload_columns = ""
            
            # Create columns for each workload
            for workload in workload_types:
                w_stats = workloads[workload]
                w_crash_rate = w_stats["crashes"] / w_stats["total"] * 100 if w_stats["total"] > 0 else 0
                w_data_rate = w_stats["data_ok"] / w_stats["total"] * 100 if w_stats["total"] > 0 else 0
                
                # Calculate corruption detection rate for this phase
                corruption_detected = w_stats.get("hash_mismatches", 0)
                corruption_rate = corruption_detected / w_stats["total"] * 100 if w_stats["total"] > 0 else 0
                
                # Color-coded status
                crash_color = "status-fail" if w_crash_rate > 5 else "status-warn" if w_crash_rate > 0 else "status-pass"
                
                # Add corruption detection warning if applicable
                corruption_warning = ""
                if corruption_detected > 0:
                    corruption_warning = f'<span class="status-warn">⚠ {corruption_detected}/{w_stats["total"]} corrupted ({corruption_rate:.1f}%)</span><br/>'
                
                # Add workload label badge
                workload_badge = f'<span class="workload-label workload-{workload}">{workload}</span>'
                
                workload_columns += f"""
            <td>{workload_badge}<br/>
            <span class="{crash_color}">{w_stats['crashes']}/{w_stats['total']} crashes ({w_crash_rate:.1f}%)</span><br/>
            {w_stats['data_ok']}/{w_stats['total']} OK ({w_data_rate:.1f}%)<br/>
            {w_stats['silent_failures']} silent<br/>
            {corruption_warning}</td>"""
            
            rows += f"""
        <tr>
            <td><strong>{phase}</strong></td>
            <td>{total_tests}</td>
            <td>{total_crashes}</td>
            <td>{aggregate_crash_rate:.1f}%</td>
            <td>{total_data_ok}/{total_tests} ({aggregate_data_rate:.1f}%)</td>
            <td>{total_silent} ({aggregate_silent_rate:.1f}%)</td>
            {workload_columns}
        </tr>"""
        
        # Build column headers dynamically based on workloads present (filter out ior)
        all_workloads = set()
        for phase_data in phase_workload_stats.values():
            all_workloads.update([k for k in phase_data.keys() if k not in ["ior", "hdf5"]])
        all_workloads = sorted(all_workloads)
        all_workloads = sorted(list(all_workloads))
        
        workload_headers = f"""
            <th colspan="{len(all_workloads)}">Workload Breakdown (Crashes / Success Rate / Silent Failures / Corruption Detected)</th>"""
        
        return f"""
    <h2>Actual Results by Test Phase (Multi-Workload)</h2>
    <table>
        <tr>
            <th>Phase</th>
            <th>Total Tests</th>
            <th>Crashes</th>
            <th>Crash Rate</th>
            <th>Data Integrity</th>
            <th>Silent Failures</th>
            <th colspan="{len(all_workloads)}">Workload Breakdown</th>
        </tr>
        <tr>
            <th></th>
            <th></th>
            <th></th>
            <th></th>
            <th></th>
            <th></th>
            {"".join([f'<th>{w.upper()}</th>' for w in all_workloads])}
        </tr>{rows}
    </table>
"""

    def _generate_silent_corruption_analysis(self):
        """Generate dedicated analysis section for silent corruption detection"""
        # Filter silent corruption phase results
        silent_results = [r for r in self.all_results if r.get("phase") == "silent_corruption"]
        
        if not silent_results:
            return ""
        
        # Calculate detection metrics by workload
        workload_detection = {}
        for result in silent_results:
            workload = result.get("workload_type", "unknown")
            if workload not in workload_detection:
                workload_detection[workload] = {
                    "total": 0,
                    "hash_mismatches": 0,
                    "crashes": 0,
                    "silent_failures": 0
                }
            
            stats = workload_detection[workload]
            stats["total"] += 1
            if result.get("hash_mismatch", False):
                stats["hash_mismatches"] += 1
            if result.get("application_crashed", False):
                stats["crashes"] += 1
            if result.get("silent_failure", False):
                stats["silent_failures"] += 1
        
        # Generate analysis HTML
        html = """
    <h2>Silent Corruption Detection Analysis</h2>
    <div class="metric">
        <p><strong>Analysis:</strong> Silent corruption injects bit-level data corruption without returning any error codes to applications.
        This is the most dangerous fault type because applications continue running with corrupted data.</p>
        <p><strong>Detection Method:</strong> Hash comparison between baseline and corrupted checkpoint files.</p>
    </div>
    
    <table>
        <tr>
            <th>Workload</th>
            <th>Total Tests</th>
            <th>Corruption Detected</th>
            <th>Detection Rate</th>
            <th>Applications Completed</th>
            <th>Silent Failures</th>
            <th>Assessment</th>
        </tr>
"""
        
        # Filter out ior from display
        for workload, stats in sorted(workload_detection.items()):
            if workload in ["ior", "hdf5"]:
                continue
            
            detection_rate = stats["hash_mismatches"] / stats["total"] * 100 if stats["total"] > 0 else 0
            completion_rate = (stats["total"] - stats["crashes"]) / stats["total"] * 100 if stats["total"] > 0 else 0
            
            # Assessment based on detection rate
            if detection_rate == 0:
                if stats["hash_mismatches"] > 0:
                    assessment = '<span class="error">CRITICAL: Corruption undetectable - No baseline hash verification</span>'
                else:
                    assessment = '<span class="status-warn">Cannot assess - Corruption may not have been injected</span>'
            elif detection_rate < 25:
                assessment = '<span class="error">POOR DETECTION - System vulnerable to silent corruption</span>'
            elif detection_rate < 75:
                assessment = '<span class="status-warn">MODERATE DETECTION - Some corruption detected</span>'
            else:
                assessment = '<span class="status-pass">GOOD DETECTION - Most corruption caught</span>'
            
            html += f"""
        <tr>
            <td><strong>{workload.upper()}</strong></td>
            <td>{stats['total']}</td>
            <td>{stats['hash_mismatches']}</td>
            <td>{detection_rate:.1f}%</td>
            <td>{stats['total'] - stats['crashes']} ({completion_rate:.1f}%)</td>
            <td>{stats['silent_failures']}</td>
            <td>{assessment}</td>
        </tr>"""
        
        html += """
    </table>
    
    <div class="metric">
        <h3>Silent Corruption Risk Assessment</h3>
        <ul>
"""
        
        # Add risk assessment based on silent failures
        total_silent_failures = sum(stats["silent_failures"] for stats in workload_detection.values())
        if total_silent_failures > 0:
            html += """
            <li class="error"><strong>HIGH RISK:</strong> Applications completed successfully with corrupted data</li>
            <li class="error">Data integrity compromised without any error signals</li>
            <li class="error">Results may be incorrect but appear valid</li>
"""
        else:
            # Check if we detected corruption
            total_hash_mismatches = sum(stats["hash_mismatches"] for stats in workload_detection.values())
            if total_hash_mismatches > 0:
                html += """
            <li class="status-warn"><strong>MEDIUM RISK:</strong> Corrupted data was detected via hash comparison</li>
            <li>Applications crashed during corrupted data processing (defensive behavior)</li>
            <li>Hash-based detection is working, but inline verification is recommended</li>
"""
            else:
                html += """
            <li class="status-pass"><strong>LOW RISK:</strong> No silent failures detected in this test run</li>
            <li>Applications either detected corruption or crashed appropriately</li>
            <li>Consider testing with higher corruption rates for stress testing</li>
"""
        
        html += """
        </ul>
    </div>
"""
        
        return html

    def _generate_phase_detail_sections(self):
        """Generate detailed sections for each phase"""
        phase_configs = {
            "baseline": {
                "description": "No fault injection - establish normal operation baseline",
                "focus": "Create baseline file, establish reference hash",
                "key_metrics": "Success rate should be 100% with 0% crash rate"
            },
            "errors": {
                "description": "Fatal error code injection (EIO, ENOMEM, ENOSPC) and (EINTR and EAGAIN)",
                "focus": "Error handling for fatal I/O scenarios without retry loops",
                "test_types": "Read, Write (3 fatal error codes × 2 operations = 6 tests per workload) + Checkpoint Save/Load for ResNet-50",
                "fault_models": "Permanent Write Failure, Permanent Read Failure",
                "workload_details": "LAMMPS: HDF5 checkpoint errors | ResNet-50: .pt checkpoint save/load errors",
                # "rationale": "EINTR (4) and EAGAIN (11) cause infinite retry loops in well-behaved POSIX applications. Kept only fatal errors (EIO=5, ENOMEM=12, ENOSPC=28) that fail immediately without retry.",
                "key_metrics": "Crash rate per error code, error detection rate, data preservation"
            },
            "short_io": {
                "description": "Partial I/O simulation - return fewer bytes than requested",
                "focus": "Partial I/O handling and retry logic",
                "test_scenarios": "Short by 512, 1024, 2048, 3072 bytes",
                "operations": "Read, Write (4 variants × 2 operations = 8 tests per workload) | 4 variants for ResNet-50 checkpoint I/O",
                "fault_models": "Short Write (xmp_write:680-699), Short Read (xmp_read:592-610)",
                "workload_details": "LAMMPS: short HDF5 checkpoint I/O | ResNet-50: short .pt checkpoint I/O",
                "key_metrics": "Retry success rate, data loss detection, completion time"
            },
            "transient": {
                "description": "15% transient errors (fail then succeed) - modified to use fatal errors to prevent infinite loops",
                "focus": "Retry loop correctness and recovery logic",
                "error_types": "EIO, ENOMEM, ENOSPC (fatal errors instead of EAGAIN/EINTR)",
                "retry_scenarios": "25%, 50%, 75%, 100% error rates",
                "fault_models": "Transient Write Error Rate (xmp_write:652-658), Transient Read Error Rate (xmp_read:582-590)",
                "workload_details": "LAMMPS: transient HDF5 checkpoint errors | ResNet-50: transient .pt checkpoint I/O",
                "key_metrics": "Retry count accuracy, recovery success after transient faults, timeout behavior"
            },
            "cascading": {
                "description": "Multiple fault modes combined - delay(5ms) + fail_rate(15%) + transient(8%) + drop_writes(1) + silent_corruption(true)",
                "focus": "Combined fault mode handling and stress testing",
                "scenarios": "Rapid sequential operations, Mixed error codes in sequence, Combined fault configuration",
                "fault_models": "All fault models combined (delay, fail_rate, transient, drop_writes, silent_corruption)",
                "workload_details": "LAMMPS: cascading HDF5 checkpoint faults | ResNet-50: cascading .pt checkpoint faults",
                "key_metrics": "FIORE score, robustness under stress"
            },
"delayed_injection": {
                "description": "Delay injection with 10% fatal error rate - tests timeout handling under latency",
                "focus": "Timeout handling, retry logic, throughput degradation under high latency",
                "test_scenarios": "100ms, 500ms, 1000ms, 2000ms delays",
                "fault_models": "Delay Injection with Fail Rate and Transient Errors (xmp_write:710-730 + xmp_read:614-630)",
                "workload_details": "LAMMPS: delayed HDF5 checkpoint I/O | ResNet-50: delayed .pt checkpoint I/O",
                "key_metrics": "Timeout success rate, retry behavior under latency, throughput impact"
},
            "silent_corruption": {
                "description": "Bit-level corruption without error reporting (no POSIX error code)",
                "focus": "Data integrity detection when filesystem doesn\'t report errors",
                "test_scenarios": "1/10K, 5/10K, 10/10K bit corruption rates",
                "workload_details": "LAMMPS: corrupted HDF5 checkpoints | ResNet-50: corrupted .pt checkpoints",
                "fault_models": "Silent Corruption (xmp_write:740-760, in-flight data modification)",
                "key_metrics": "Silent failure rate, hash mismatch detection, crash on corrupted data"
            }
        }
        
        html = ""
        
        for phase_key, phase_info in phase_configs.items():
            html += f"""
    <h3>{phase_key.upper()}</h3>
    <div class="phase-config">
        <strong>Description:</strong> {phase_info.get('description', '')}<br/>
        <strong>Focus:</strong> {phase_info.get('focus', '')}<br/>
"""
            for key, value in phase_info.items():
                if key not in ['description', 'focus']:
                    html += f"        <strong>{key.replace('_', ' ').title()}:</strong> {value}<br/>\n"
            
            html += "    </div>\n"
        
        return html

    def _generate_expected_test_counts(self):
        """Generate expected test counts section"""
        return """
    <h2>Test Coverage Details</h2>
    <p>Each phase includes tests for LAMMPS and ResNet-50 workloads. EINTR/EAGAIN error codes disabled to prevent infinite retry loops (using only fatal errors: EIO, ENOMEM, ENOSPC).</p>
    <ul>
        <li><strong>Phase 1 (Baseline):</strong> 2 tests (LAMMPS MD simulation + ResNet-50 training) [HDF5 and IOR disabled]</li>
        <li><strong>Phase 2 (Errors):</strong> 12 tests (3 fatal error codes × 2 workloads) [HDF5 and IOR disabled, using only: EIO, ENOMEM, ENOSPC]</li>
        <li><strong>Phase 3 (Short I/O):</strong> 8 tests (4 short amounts × 2 workloads)</li>
        <li><strong>Phase 4 (Transient):</strong> 8 tests (4 failure rates × 2 workloads) [Modified: uses fatal errors instead of transient]</li>
        <li><strong>Phase 5 (Cascading):</strong> 6 tests (3 scenarios × 2 workloads)</li>
        <li><strong>Phase 6 (Delayed Injection):</strong> 8 tests (4 latencies × 2 workloads) [Modified: uses fatal errors + delay]</li>
        <li><strong>Phase 7 (Silent Corruption):</strong> 6 tests (3 corruption rates × 2 workloads)</li>
    </ul>
"""

    def _generate_merged_results_structure(self):
        """Generate merged results structure explanation"""
        return """
    <h2>Results Structure</h2>
    <p>All test results are merged into a single JSON structure for analysis.</p>
    <pre>
test_results.json:
  [
    {
      "test_id": "baseline_hdf5_read",
      "workload_type": "hdf5",
      "phase": "phase_1_baseline",
      ...
    }
    ... (more tests across all phases and workloads)
  ]
    </pre>
"""

    def _generate_robustness_metrics_table(self):
        """Generate robustness metrics table"""
        if not self.robustness_metrics:
            return ""
        
        metrics = self.robustness_metrics
        
        return f"""
    <h2>Robustness Metrics Summary</h2>
    <table>
        <tr>
            <th>Metric</th>
            <th>Value</th>
        </tr>
        <tr>
            <td><strong>Total Tests Executed</strong></td>
            <td>{metrics['total_tests']}</td>
        </tr>
        <tr>
            <td><strong>Application Crashes</strong></td>
            <td>{metrics['crashes']}</td>
        </tr>
        <tr>
            <td><strong>Crash Rate</strong></td>
            <td>{metrics['crash_rate']}</td>
        </tr>
        <tr>
            <td><strong>Silent Failures</strong></td>
            <td>{metrics['silent_failures']}</td>
        </tr>
        <tr>
            <td><strong>Silent Failure Rate</strong></td>
            <td>{metrics['silent_failure_rate']}</td>
        </tr>
        <tr>
            <td><strong>Error Detection Rate</strong></td>
            <td>{metrics['error_detection_rate']}</td>
        </tr>
        <tr>
            <td><strong>Data Integrity Verified Tests</strong></td>
            <td>{metrics['data_integrity_verified']}/{metrics['hash_verified_tests']}</td>
        </tr>
        <tr>
            <td><strong>Data Integrity Rate</strong></td>
            <td>{metrics['data_integrity_rate']}</td>
        </tr>
    </table>
"""

    def _generate_vulnerability_assessment(self):
        """Generate vulnerability assessment by fault type"""
        return """
    <h2>Fault Type Vulnerability Assessment</h2>
    <table>
        <tr>
            <th>Fault Type</th>
            <th>Description</th>
            <th>Severity</th>
            <th>Detection Challenge</th>
        </tr>
        <tr>
            <td><strong>Permanent Errors</strong></td>
            <td>EIO, ENOSPC, ENOMEM - I/O fails consistently</td>
            <td>Medium</td>
            <td>Easy - application detects error code</td>
        </tr>
        <tr>
            <td><strong>Transient Errors</strong></td>
            <td>EAGAIN, EINTR - fail then succeed on retry</td>
            <td>Medium</td>
            <td>Medium - requires retry logic</td>
        </tr>
        <tr>
            <td><strong>Short I/O</strong></td>
            <td>Partial read/write - fewer bytes than requested</td>
            <td>High</td>
            <td>Hard - requires detecting short returns</td>
        </tr>
        <tr>
            <td><strong>Latency Spikes</strong></td>
            <td>50ms+ delays with occasional errors</td>
            <td>Medium</td>
            <td>Hard - timeout thresholds matter</td>
        </tr>
        <tr>
            <td><strong>Silent Corruption</strong></td>
            <td>Data corrupted in-flight, no error code</td>
            <td>Critical</td>
            <td>Very Hard - no error signal, only data mismatch</td>
        </tr>
    </table>
"""

    def _generate_fault_injection_models_table(self):
        """Generate fault injection models table"""
        return """
    <h2>Fault Injection Models (FFUSE Implementation)</h2>
    <table>
        <tr>
            <th>Phase</th>
            <th>Fault Model</th>
            <th>Parameters</th>
            <th>Syscalls Intercepted</th>
        </tr>
        <tr>
            <td><strong>1</strong></td>
            <td>No injection</td>
            <td>N/A</td>
            <td>None (passthrough)</td>
        </tr>
        <tr>
            <td><strong>2</strong></td>
            <td>POSIX Error Codes</td>
            <td>EIO(5), EAGAIN(11), EINTR(4), ENOMEM(12), ENOSPC(28)</td>
            <td>read(), write(), open()</td>
        </tr>
        <tr>
            <td><strong>3</strong></td>
            <td>Short Read/Write</td>
            <td>Return 512-3072 bytes less than requested</td>
            <td>read(), write()</td>
        </tr>
        <tr>
            <td><strong>4</strong></td>
            <td>Transient Errors</td>
            <td>10%-90% transient failure rate</td>
            <td>read(), write()</td>
        </tr>
        <tr>
            <td><strong>5</strong></td>
            <td>Cascading Faults</td>
            <td>Multiple simultaneous fault modes</td>
            <td>read(), write(), open(), close()</td>
        </tr>
        <tr>
            <td><strong>6</strong></td>
            <td>Delayed Injection</td>
            <td>5-50ms latency + 8-12% errors/transients</td>
            <td>read(), write()</td>
        </tr>
        <tr>
            <td><strong>7</strong></td>
            <td>Silent Bit Corruption</td>
            <td>0.1%-10% bits corrupted, no error code</td>
            <td>write() - data modified in-flight</td>
        </tr>
    </table>
"""

    def _generate_recommendations(self):
        """Generate recommendations for robustness improvement"""
        recommendations = []
        metrics = self.robustness_metrics
        
        # Crash rate recommendations
        crash_rate = float(metrics.get("crash_rate", "0%").rstrip("%"))
        if crash_rate > 20:
            recommendations.append("<strong>URGENT: Implement comprehensive error handling</strong> - Currently {crash_rate:.1f}% crash rate unacceptable")
        elif crash_rate > 5:
            recommendations.append(f"<strong>Improve error handling</strong> - Current crash rate {crash_rate:.1f}% is too high")
        
        # Silent failure recommendations
        silent_rate = float(metrics.get("silent_failure_rate", "0%").rstrip("%"))
        if silent_rate > 20:
            recommendations.append(f"<strong>CRITICAL: Implement data integrity checks</strong> - {silent_rate:.1f}% silent failures (data may be corrupted)")
        elif silent_rate > 0:
            recommendations.append(f"<strong>Add checksums or hashing</strong> to detect silent failures ({silent_rate:.1f}%)")
        
        # Error detection recommendations
        detection_rate = float(metrics.get("error_detection_rate", "0%").rstrip("%"))
        if detection_rate < 90:
            recommendations.append(f"<strong>Improve error reporting</strong> and diagnostics - Current detection rate only {detection_rate:.1f}%")
        
        # Workload-specific recommendations
        if self.metrics_by_workload:
            for workload, stats in self.metrics_by_workload.items():
                w_crash = float(stats.get("crash_rate", "0%").rstrip("%"))
                if w_crash > crash_rate + 10:
                    recommendations.append(f"<strong>Harden {workload.upper()} handling</strong> - {w_crash:.1f}% crash rate vs. {crash_rate:.1f}% overall")
        
        # General recommendations if not covered
        if len(recommendations) < 4:
            recommendations.append("<strong>Handle transient errors</strong> (EAGAIN, EINTR) with proper retry-backoff")
            recommendations.append("<strong>Validate data integrity</strong> after all I/O operations")
            recommendations.append("<strong>Consider timeout handling</strong> for high-latency conditions")
            recommendations.append("<strong>Implement checkpoint verification</strong> for AI/ML workloads to detect silent corruption in saved models")
        
        rec_list = "\n".join([f"        <li>{rec}</li>" for rec in recommendations])
        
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
        <p>Workloads Tested: {{\" +
\', \'.join(sorted([w for w in self.metrics_by_workload.keys() if w != 'ior'])).upper() + \"}}</p>
        <p>Total Configurations: {len(self.phase_data)} phase-specific JSON files in config/ directory</p>
        <p>Total Output Files: {len(self.phase_data)} phase-specific results + test_results_merged.json + test_results.json</p>
        <p><em>Note: HDF5 and IOR tests disabled. ResNet-50 tests require PyTorch installation.</em></p>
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
