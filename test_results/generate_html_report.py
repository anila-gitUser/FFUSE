#!/usr/bin/env python3
"""
Generate HTML report from test results
"""

import json
import sys
from pathlib import Path
from datetime import datetime

class HTMLReportGenerator:
    """Generate HTML report from test results"""
    
    def __init__(self, summary_file="/home/anila/test_results/test_summary.json",
                 findings_file="/home/anila/test_results/research_findings.json",
                 results_file="/home/anila/test_results/test_results.json"):
        self.summary_file = Path(summary_file)
        self.findings_file = Path(findings_file)
        self.results_file = Path(results_file)
        
        self.summary = {}
        self.findings = {}
        self.results = []
        
        self.load_data()
    
    def load_data(self):
        """Load all data files"""
        if self.summary_file.exists():
            with open(self.summary_file) as f:
                self.summary = json.load(f)
        
        if self.findings_file.exists():
            with open(self.findings_file) as f:
                self.findings = json.load(f)
        
        if self.results_file.exists():
            with open(self.results_file) as f:
                self.results = json.load(f)
                if isinstance(self.results, dict) and "test_results" in self.results:
                    self.results = self.results["test_results"]
    
    def generate_html(self):
        """Generate HTML report"""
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
    </style>
</head>
<body>
    <h1>HDF5 Fault Injection Testing Report</h1>
"""

        html += self._generate_executive_summary()
        html += self._generate_robustness_assessment()
        html += self._generate_key_findings()
        html += self._generate_by_phase_table()
        html += self._generate_by_error_table()
        html += self._generate_critical_weaknesses()
        html += self._generate_strengths()
        html += self._generate_recommendations()
        html += "</body>\n</html>"
        
        return html
    
    def _generate_executive_summary(self):
        """Generate executive summary section"""
        total = self.summary.get("total_tests", len(self.results))
        passed = self.summary.get("passed", 0)
        failed = self.summary.get("failed", 0)
        silent = self.summary.get("silent_failures", 0)
        data_ok = self.summary.get("data_integrity_ok", 0)
        
        pass_rate = (passed / total * 100) if total > 0 else 0
        fail_rate = (failed / total * 100) if total > 0 else 0
        
        return f"""
    <h2>Executive Summary</h2>
    <div class="metric">
        <strong>Total Tests:</strong> {total}<br/>
        <strong>Passed:</strong> <span class="status-pass">{passed} ({pass_rate:.1f}%)</span><br/>
        <strong>Failed (Crashed):</strong> <span class="status-fail">{failed} ({fail_rate:.1f}%)</span><br/>
        <strong>Silent Failures:</strong> <span class="status-warn">{silent}</span><br/>
        <strong>Data Integrity OK:</strong> {data_ok} tests
    </div>
"""
    
    def _generate_robustness_assessment(self):
        """Generate robustness assessment section"""
        q3 = self.findings.get("research_questions", {}).get("Q3_robustness", {})
        fiore_score = q3.get("fiore_score", "N/A")
        crash_rate = q3.get("crash_rate", "N/A")
        assessment = q3.get("assessment", "N/A")
        
        assessment_class = "status-pass" if "EXCELLENT" in assessment or "GOOD" in assessment else "status-fail"
        
        return f"""
    <h2>Robustness Assessment</h2>
    <div class="metric">
        <strong>FIORE Score:</strong> {fiore_score}<br/>
        <strong>Crash Rate:</strong> <span class="{'status-fail' if float(crash_rate.rstrip('%')) > 5 else 'status-pass'}">{crash_rate}</span><br/>
        <strong>Assessment:</strong> <span class="{assessment_class}">{assessment}</span>
    </div>
"""
    
    def _generate_key_findings(self):
        """Generate key findings section"""
        q1 = self.findings.get("research_questions", {}).get("Q1_fault_handling", {})
        q2 = self.findings.get("research_questions", {}).get("Q2_wrong_results", {})
        q5 = self.findings.get("research_questions", {}).get("Q5_short_io", {})
        
        detection_rate = q1.get("result", "N/A")
        silent_rate = q2.get("metrics", {}).get("silent_failure_rate", "N/A")
        retry_rate = q5.get("retry_rate", "N/A")
        integrity_rate = q5.get("data_integrity_rate", "N/A")
        
        return f"""
    <h2>Key Findings</h2>
    
    <h3>Fault Handling Capability</h3>
    <div class="metric">
        <strong>Error Detection Rate:</strong> <span class="{'status-fail' if float(detection_rate.rstrip('%')) < 50 else 'status-pass'}">{detection_rate}</span>
    </div>
    
    <h3>Data Integrity</h3>
    <div class="metric">
        <strong>Silent Failure Rate:</strong> <span class="{'status-fail' if float(silent_rate.rstrip('%')) > 5 else 'status-pass'}">{silent_rate}</span><br/>
        <strong>Data Corruption Rate:</strong> {q2.get('metrics', {}).get('data_corruption_rate', 'N/A')}
    </div>
    
    <h3>Short I/O Handling</h3>
    <div class="metric">
        <strong>Retry Rate:</strong> <span class="{'status-warn' if float(retry_rate.rstrip('%')) < 50 else 'status-pass'}">{retry_rate}</span><br/>
        <strong>Data Integrity Rate:</strong> <span class="{'status-pass' if float(integrity_rate.rstrip('%')) > 90 else 'status-fail'}">{integrity_rate}</span><br/>
        <strong>Assessment:</strong> {q5.get('assessment', 'N/A')}
    </div>
"""
    
    def _generate_by_phase_table(self):
        """Generate table grouped by test phase"""
        by_phase = self.findings.get("research_questions", {}).get("Q4_working_conditions", {}).get("by_test_phase", {})
        
        rows = ""
        for phase, stats in sorted(by_phase.items()):
            if phase == "merged":
                continue
            total = stats.get("total_tests", stats.get("total", 0))
            crashes = stats.get("crashes", 0)
            crash_rate = stats.get("crash_rate", "0%")
            data_ok = stats.get("data_integrity_ok", "N/A")
            
            crash_class = "status-fail" if crashes > 0 else "status-pass"
            
            rows += f"""
        <tr>
            <td>{phase}</td>
            <td>{total}</td>
            <td class="{crash_class}">{crashes}</td>
            <td class="{crash_class}">{crash_rate}</td>
            <td>{data_ok if data_ok != 'N/A' else 'Unknown'}</td>
        </tr>"""
        
        return f"""
    <h2>Results by Test Phase</h2>
    <table>
        <tr>
            <th>Phase</th>
            <th>Total Tests</th>
            <th>Crashes</th>
            <th>Crash Rate</th>
            <th>Data Integrity OK</th>
        </tr>
{rows}
    </table>
"""
    
    def _generate_by_error_table(self):
        """Generate table grouped by error code"""
        by_error = self.findings.get("research_questions", {}).get("Q4_working_conditions", {}).get("by_error_type", {})
        
        rows = ""
        for error_code, stats in sorted(by_error.items()):
            total = stats.get("total_tests", 0)
            crashes = stats.get("crashes", 0)
            crash_rate = stats.get("crash_rate", "0%")
            silent = stats.get("silent_failures", 0)
            silent_rate = stats.get("silent_failure_rate", "0%")
            assessment = stats.get("assessment", "N/A")
            
            crash_class = "status-fail" if crashes > 0 else "status-pass"
            silent_class = "status-fail" if float(silent_rate.rstrip('%')) > 20 else "status-warn" if float(silent_rate.rstrip('%')) > 5 else "status-pass"
            
            rows += f"""
        <tr>
            <td>{error_code}</td>
            <td>{total}</td>
            <td class="{crash_class}">{crashes}</td>
            <td class="{crash_class}">{crash_rate}</td>
            <td class="{silent_class}">{silent} ({silent_rate})</td>
            <td>{assessment}</td>
        </tr>"""
        
        return f"""
    <h2>Results by Error Type</h2>
    <table>
        <tr>
            <th>Error Code</th>
            <th>Total Tests</th>
            <th>Crashes</th>
            <th>Crash Rate</th>
            <th>Silent Failures</th>
            <th>Assessment</th>
        </tr>
{rows}
    </table>
"""
    
    def _generate_critical_weaknesses(self):
        """Generate critical weaknesses section"""
        weaknesses = self.findings.get("critical_weaknesses", [])
        
        items = ""
        for w in weaknesses:
            items += f'        <li class="error">{w}</li>\n'
        
        return f"""
    <h2>Critical Weaknesses</h2>
    <ul>
{items}    </ul>
"""
    
    def _generate_strengths(self):
        """Generate strengths section"""
        strengths = self.findings.get("strengths", [])
        
        if not strengths:
            return """
    <h2>Strengths</h2>
    <ul>
        <li class="warning">No significant strengths identified</li>
    </ul>
"""
        
        items = ""
        for s in strengths:
            items += f'        <li class="success">{s}</li>\n'
        
        return f"""
    <h2>Strengths</h2>
    <ul>
{items}    </ul>
"""
    
    def _generate_recommendations(self):
        """Generate recommendations section"""
        recommendations = self.findings.get("recommendations", [])
        
        items = ""
        for r in recommendations:
            items += f'        <li>{r}</li>\n'
        
        return f"""
    <h2>Recommendations</h2>
    <ol>
{items}    </ol>
    
    <footer>
        <p>Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
        <p>Test Results: {self.results_file}</p>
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