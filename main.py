import psutil
import platform
import time
import cpuinfo
import subprocess
import os
import json
import tkinter as tk
from tkinter import ttk

info = cpuinfo.get_cpu_info()

CPP_CODE = """#include <iostream>
#include <chrono>
#include <random>
#include <fstream>
#include <vector>
#include <algorithm>

using namespace std;

int main() {
    const int iterations = 10'000'000;
    typedef chrono::high_resolution_clock Clock;
    
    random_device rd;
    mt19937 gen(rd());
    uniform_int_distribution<int> dist(1, 1000);
    
    int a = dist(gen);
    int b = dist(gen);
    if (a < b) swap(a, b);
    
    int result;
    long long duration;
    
    // Start JSON output
    cout << "{" << endl;
    
    // ADD
    {
        auto t1 = Clock::now();
        for (int i = 0; i < iterations; ++i) {
            asm("addl %%ebx, %%eax;" : "=a"(result) : "a"(a), "b"(b));
        }
        auto t2 = Clock::now();
        duration = chrono::duration_cast<chrono::nanoseconds>(t2 - t1).count();
        cout << "  \\"add_ns\\": " << (double)duration / iterations << "," << endl;
    }
    
    // SUB
    {
        auto t1 = Clock::now();
        for (int i = 0; i < iterations; ++i) {
            asm("subl %%ebx, %%eax;" : "=a"(result) : "a"(a), "b"(b));
        }
        auto t2 = Clock::now();
        duration = chrono::duration_cast<chrono::nanoseconds>(t2 - t1).count();
        cout << "  \\"sub_ns\\": " << (double)duration / iterations << "," << endl;
    }
    
    // MUL
    {
        auto t1 = Clock::now();
        for (int i = 0; i < iterations; ++i) {
            asm("imull %%ebx, %%eax;" : "=a"(result) : "a"(a), "b"(b));
        }
        auto t2 = Clock::now();
        duration = chrono::duration_cast<chrono::nanoseconds>(t2 - t1).count();
        cout << "  \\"mul_ns\\": " << (double)duration / iterations << "," << endl;
    }
    
    // DIV
    {
        auto t1 = Clock::now();
        for (int i = 0; i < iterations; ++i) {
            asm("movl $0, %%edx;"
                "idivl %%ebx;"
                : "=a"(result) : "a"(a), "b"(b) : "%edx");
        }
        auto t2 = Clock::now();
        duration = chrono::duration_cast<chrono::nanoseconds>(t2 - t1).count();
        cout << "  \\"div_ns\\": " << (double)duration / iterations << "," << endl;
    }
    
    // AND
    {
        auto t1 = Clock::now();
        for (int i = 0; i < iterations; ++i) {
            asm("andl %%ebx, %%eax;" : "=a"(result) : "a"(a), "b"(b));
        }
        auto t2 = Clock::now();
        duration = chrono::duration_cast<chrono::nanoseconds>(t2 - t1).count();
        cout << "  \\"and_ns\\": " << (double)duration / iterations << "," << endl;
    }
    
    // OR
    {
        auto t1 = Clock::now();
        for (int i = 0; i < iterations; ++i) {
            asm("orl %%ebx, %%eax;" : "=a"(result) : "a"(a), "b"(b));
        }
        auto t2 = Clock::now();
        duration = chrono::duration_cast<chrono::nanoseconds>(t2 - t1).count();
        cout << "  \\"or_ns\\": " << (double)duration / iterations << "," << endl;
    }
    
    // XOR
    {
        auto t1 = Clock::now();
        for (int i = 0; i < iterations; ++i) {
            asm("xorl %%ebx, %%eax;" : "=a"(result) : "a"(a), "b"(b));
        }
        auto t2 = Clock::now();
        duration = chrono::duration_cast<chrono::nanoseconds>(t2 - t1).count();
        cout << "  \\"xor_ns\\": " << (double)duration / iterations << "," << endl;
    }
    
    // NOT
    {
        auto t1 = Clock::now();
        for (int i = 0; i < iterations; ++i) {
            asm("notl %%eax;" : "=a"(result) : "a"(a));
        }
        auto t2 = Clock::now();
        duration = chrono::duration_cast<chrono::nanoseconds>(t2 - t1).count();
        cout << "  \\"not_ns\\": " << (double)duration / iterations << "," << endl;
    }
    
    // DISK I/O TESTS
    {
        const size_t BLOCK_SIZE = 100 * 1024 * 1024;
        const string FILENAME = "test_block.bin";
        
        vector<char> data(BLOCK_SIZE);
        random_device rd;
        mt19937 gen(rd());
        uniform_int_distribution<int> byte_dist(0, 255);
        
        for (size_t i = 0; i < BLOCK_SIZE; ++i) {
            data[i] = byte_dist(gen);
        }
        
        // WRITE TEST
        auto write_start = Clock::now();
        ofstream outFile(FILENAME, ios::binary);
        outFile.write(reinterpret_cast<const char*>(data.data()), BLOCK_SIZE);
        outFile.close();
        auto write_end = Clock::now();
        
        long long write_duration = chrono::duration_cast<chrono::nanoseconds>(write_end - write_start).count();
        double write_time_sec = write_duration / 1e9;
        double size_mb = static_cast<double>(BLOCK_SIZE) / (1024.0 * 1024.0);
        double write_speed = size_mb / write_time_sec;
        
        cout << "  \\"disk_write_mbps\\": " << write_speed << "," << endl;
        
        // READ TEST
        vector<char> read_data(BLOCK_SIZE);
        auto read_start = Clock::now();
        ifstream inFile(FILENAME, ios::binary);
        inFile.read(reinterpret_cast<char*>(read_data.data()), BLOCK_SIZE);
        inFile.close();
        auto read_end = Clock::now();
        
        long long read_duration = chrono::duration_cast<chrono::nanoseconds>(read_end - read_start).count();
        double read_time_sec = read_duration / 1e9;
        double read_speed = size_mb / read_time_sec;
        
        cout << "  \\"disk_read_mbps\\": " << read_speed << "," << endl;
        
        remove(FILENAME.c_str());
    }
    
    // MEMORY COPY TEST
    {
        const size_t BLOCK_SIZE = 100 * 1024 * 1024;
        long long total_duration = 0;
        
        vector<char> data(BLOCK_SIZE, 0);
        
        for (int i = 0; i < 10; ++i) {
            auto tstart = Clock::now();
            vector<char> copy = data;
            auto tafter = Clock::now();
            duration = chrono::duration_cast<chrono::nanoseconds>(tafter - tstart).count();
            total_duration += duration;
        }
        
        double avg_duration = static_cast<double>(total_duration) / 10.0;
        double size_mb = static_cast<double>(BLOCK_SIZE) / (1024.0 * 1024.0);
        double avg_speed = size_mb / (avg_duration / 1e9);
        
        cout << "  \\"memory_copy_mbps\\": " << avg_speed << endl;
    }
    
    cout << "}" << endl;
    
    return 0;
}
"""


def run_cpp_benchmark():
    CPP_FILENAME = "cpu_benchmark.cpp"
    EXE_FILENAME = (
        "cpu_benchmark.exe" if platform.system() == "Windows" else "cpu_benchmark"
    )

    try:
        with open(CPP_FILENAME, "w") as f:
            f.write(CPP_CODE)

        compile_cmd = ["g++", CPP_FILENAME, "-o", EXE_FILENAME]
        compile_result = subprocess.run(compile_cmd, capture_output=True, text=True)

        if compile_result.returncode != 0:
            return {"error": f"Compilation failed: {compile_result.stderr}"}

        # Run
        if platform.system() == "Windows":
            run_result = subprocess.run([EXE_FILENAME], capture_output=True, text=True)
        else:
            run_result = subprocess.run(
                [f"./{EXE_FILENAME}"], capture_output=True, text=True
            )

        if os.path.exists(EXE_FILENAME):
            os.remove(EXE_FILENAME)
        if os.path.exists(CPP_FILENAME):
            os.remove(CPP_FILENAME)

        if run_result.returncode == 0:
            # Parse JSON output
            return json.loads(run_result.stdout)
        else:
            return {"error": f"Execution failed: {run_result.stderr}"}

    except Exception as e:
        return {"error": str(e)}


def get_system_info():
    uname = platform.uname()
    memory = psutil.virtual_memory()
    cpufreq = psutil.cpu_freq()

    return {
        "system": uname.system,
        "node": uname.node,
        "machine": uname.machine,
        "cpu_name": info["brand_raw"],
        "physical_cores": psutil.cpu_count(logical=False),
        "total_cores": psutil.cpu_count(logical=True),
        "max_freq_mhz": cpufreq.max,
        "min_freq_mhz": cpufreq.min,
        "current_freq_mhz": cpufreq.current,
        "total_memory_gb": memory.total / (1024**3),
        "available_memory_gb": memory.available / (1024**3),
        "memory_percent": memory.percent,
    }


def calculate_grade(results):
    """
    Calculate overall grade based on benchmark results.
    Returns a dict with score (0-100) and letter grade (A+ to F).
    """
    if "error" in results:
        return {"score": 0, "grade": "F", "rating": "Error"}

    weights = {
        "cpu": 0.40,
        "disk": 0.30,
        "memory": 0.30,
    }

    cpu_reference = {
        "add_ns": 0.75,
        "sub_ns": 0.8,
        "mul_ns": 1.0,
        "div_ns": 3.0,
        "and_ns": 0.7,
        "or_ns": 0.7,
        "xor_ns": 0.7,
        "not_ns": 0.7,
    }

    disk_reference = {
        "disk_write_mbps": 1500,
        "disk_read_mbps": 2000,
    }

    memory_reference = {
        "memory_copy_mbps": 5000,
    }

    # Calculate CPU score (lower time = higher score)
    cpu_score = 0
    cpu_ops = [
        "add_ns",
        "sub_ns",
        "mul_ns",
        "div_ns",
        "and_ns",
        "or_ns",
        "xor_ns",
        "not_ns",
    ]
    for op in cpu_ops:
        if op in results:
            ratio = cpu_reference[op] / max(results[op], 0.01)
            cpu_score += min(ratio * 100, 150) / len(cpu_ops)

    disk_score = 0
    disk_ops = ["disk_write_mbps", "disk_read_mbps"]
    for op in disk_ops:
        if op in results:
            ratio = results[op] / disk_reference[op]
            disk_score += min(ratio * 100, 150) / len(disk_ops)

    memory_score = 0
    if "memory_copy_mbps" in results:
        ratio = results["memory_copy_mbps"] / memory_reference["memory_copy_mbps"]
        memory_score = min(ratio * 100, 150)

    total_score = (
        cpu_score * weights["cpu"]
        + disk_score * weights["disk"]
        + memory_score * weights["memory"]
    )

    total_score = min(total_score, 100)

    if total_score >= 97:
        grade = "A+"
        rating = "Exceptional"
    elif total_score >= 93:
        grade = "A"
        rating = "Excellent"
    elif total_score >= 90:
        grade = "A-"
        rating = "Excellent"
    elif total_score >= 87:
        grade = "B+"
        rating = "Very Good"
    elif total_score >= 83:
        grade = "B"
        rating = "Good"
    elif total_score >= 80:
        grade = "B-"
        rating = "Good"
    elif total_score >= 77:
        grade = "C+"
        rating = "Above Average"
    elif total_score >= 73:
        grade = "C"
        rating = "Average"
    elif total_score >= 70:
        grade = "C-"
        rating = "Average"
    elif total_score >= 67:
        grade = "D+"
        rating = "Below Average"
    elif total_score >= 63:
        grade = "D"
        rating = "Poor"
    elif total_score >= 60:
        grade = "D-"
        rating = "Poor"
    else:
        grade = "F"
        rating = "Needs Upgrade"

    return {
        "score": round(total_score, 1),
        "grade": grade,
        "rating": rating,
        "cpu_score": round(cpu_score, 1),
        "disk_score": round(disk_score, 1),
        "memory_score": round(memory_score, 1),
    }


class BenchmarkGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("System Benchmark Tool")
        self.root.geometry("850x700")

        # Title
        title = tk.Label(root, text="System Benchmark", font=("Arial", 20, "bold"))
        title.pack(pady=10)

        # System Info Frame
        info_frame = ttk.LabelFrame(root, text="System Information", padding=10)
        info_frame.pack(fill="x", padx=20, pady=10)

        self.info_text = tk.Text(info_frame, height=8, width=90)
        self.info_text.pack()

        # Benchmark Button
        self.run_btn = ttk.Button(
            root, text="Run Benchmark", command=self.run_benchmark
        )
        self.run_btn.pack(pady=10)

        # Progress
        self.progress_label = tk.Label(root, text="", font=("Arial", 10))
        self.progress_label.pack()

        # Grade Display Frame
        self.grade_frame = ttk.LabelFrame(root, text="Overall Grade", padding=10)
        self.grade_frame.pack(fill="x", padx=20, pady=10)

        self.grade_label = tk.Label(
            self.grade_frame, text="", font=("Arial", 24, "bold"), fg="#333"
        )
        self.grade_label.pack()

        self.rating_label = tk.Label(
            self.grade_frame, text="", font=("Arial", 12), fg="#666"
        )
        self.rating_label.pack()

        self.scores_label = tk.Label(
            self.grade_frame, text="", font=("Arial", 10), fg="#444"
        )
        self.scores_label.pack()

        # Results Frame
        results_frame = ttk.LabelFrame(root, text="Detailed Results", padding=10)
        results_frame.pack(fill="both", expand=True, padx=20, pady=10)

        self.results_text = tk.Text(results_frame, height=12, width=90)
        self.results_text.pack(fill="both", expand=True)

        # Load system info
        self.load_system_info()

    def load_system_info(self):
        """Display system information"""
        info = get_system_info()
        self.info_text.delete(1.0, tk.END)
        self.info_text.insert(tk.END, f"System: {info['system']}\n")
        self.info_text.insert(tk.END, f"Machine: {info['machine']}\n")
        self.info_text.insert(tk.END, f"CPU: {info['cpu_name']}\n")
        self.info_text.insert(
            tk.END,
            f"Cores: {info['physical_cores']} physical, {info['total_cores']} logical\n",
        )
        self.info_text.insert(
            tk.END,
            f"CPU Freq: {info['current_freq_mhz']:.2f} MHz (Max: {info['max_freq_mhz']:.2f} MHz)\n",
        )
        self.info_text.insert(
            tk.END,
            f"Memory: {info['total_memory_gb']:.2f} GB total, {info['available_memory_gb']:.2f} GB available\n",
        )
        self.info_text.insert(tk.END, f"Memory Usage: {info['memory_percent']}%\n")
        self.info_text.config(state="disabled")

    def run_benchmark(self):
        """Run the benchmark and display results"""
        self.run_btn.config(state="disabled")
        self.progress_label.config(
            text="Running benchmark... This may take 30-60 seconds..."
        )
        self.results_text.delete(1.0, tk.END)
        self.grade_label.config(text="")
        self.rating_label.config(text="")
        self.scores_label.config(text="")
        self.root.update()

        results = run_cpp_benchmark()

        grade_info = calculate_grade(results)

        grade_color = {
            "A+": "#00aa00",
            "A": "#00cc00",
            "A-": "#44dd44",
            "B+": "#88cc00",
            "B": "#aacc00",
            "B-": "#cccc00",
            "C+": "#ddaa00",
            "C": "#dd8800",
            "C-": "#dd6600",
            "D+": "#dd4400",
            "D": "#dd2200",
            "D-": "#dd0000",
            "F": "#cc0000",
        }.get(grade_info["grade"], "#666")

        self.grade_label.config(
            text=f"{grade_info['grade']} - {grade_info['score']}/100", fg=grade_color
        )
        self.rating_label.config(text=grade_info["rating"])
        self.scores_label.config(
            text=f"CPU: {grade_info['cpu_score']}/100  |  Disk: {grade_info['disk_score']}/100  |  Memory: {grade_info['memory_score']}/100"
        )

        # Display results
        if "error" in results:
            self.results_text.insert(tk.END, f"ERROR: {results['error']}\n")
        else:
            self.results_text.insert(tk.END, "=" * 70 + "\n")
            self.results_text.insert(
                tk.END, "CPU ARITHMETIC OPERATIONS (avg time per operation)\n"
            )
            self.results_text.insert(tk.END, "=" * 70 + "\n")
            self.results_text.insert(tk.END, f"ADD: {results['add_ns']:.4f} ns\n")
            self.results_text.insert(tk.END, f"SUB: {results['sub_ns']:.4f} ns\n")
            self.results_text.insert(tk.END, f"MUL: {results['mul_ns']:.4f} ns\n")
            self.results_text.insert(tk.END, f"DIV: {results['div_ns']:.4f} ns\n")
            self.results_text.insert(tk.END, f"AND: {results['and_ns']:.4f} ns\n")
            self.results_text.insert(tk.END, f"OR: {results['or_ns']:.4f} ns\n")
            self.results_text.insert(tk.END, f"XOR: {results['xor_ns']:.4f} ns\n")
            self.results_text.insert(tk.END, f"NOT: {results['not_ns']:.4f} ns\n")

            self.results_text.insert(tk.END, "\n" + "=" * 70 + "\n")
            self.results_text.insert(tk.END, "DISK I/O PERFORMANCE\n")
            self.results_text.insert(tk.END, "=" * 70 + "\n")
            self.results_text.insert(
                tk.END, f"Write Speed: {results['disk_write_mbps']:.2f} MB/s\n"
            )
            self.results_text.insert(
                tk.END, f"Read Speed: {results['disk_read_mbps']:.2f} MB/s\n"
            )

            self.results_text.insert(tk.END, "\n" + "=" * 70 + "\n")
            self.results_text.insert(tk.END, "MEMORY PERFORMANCE\n")
            self.results_text.insert(tk.END, "=" * 70 + "\n")
            self.results_text.insert(
                tk.END, f"Copy Speed: {results['memory_copy_mbps']:.2f} MB/s\n"
            )

        self.progress_label.config(text="Benchmark complete!")
        self.run_btn.config(state="normal")


if __name__ == "__main__":
    root = tk.Tk()
    app = BenchmarkGUI(root)
    root.mainloop()
