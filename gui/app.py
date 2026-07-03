import requests
from PIL import Image, ImageTk
import io
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import numpy as np

from data_sources.pubchem import get_properties, CompoundNotFoundError
from data_sources.nist import get_spectra, SpectrumNotFoundError
from processing.peaks import absorbance_to_transmittance, find_ir_peaks, interpolate_to_match


class ChemIRApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Chemical IR Spectrum Viewer")
        self.root.geometry("900x700")

        # This DataFrame stores everything we've fetched/added, for later saving
        self.data = pd.DataFrame(columns=["name", "properties", "wavenumbers", "transmittance"])

        # Keeps track of the currently displayed spectrum, so peak-finding
        # and CSV-adding can operate on it
        self.current_wavenumbers = None
        self.current_transmittance = None
        self.current_name = None

        self._build_widgets()

    def _build_widgets(self):
        # --- Top input row ---
        top_frame = ttk.Frame(self.root)
        top_frame.pack(fill="x", padx=10, pady=10)

        ttk.Label(top_frame, text="Chemical name:").pack(side="left")
        self.name_entry = ttk.Entry(top_frame, width=30)
        self.name_entry.pack(side="left", padx=5)

        ttk.Button(top_frame, text="Search", command=self.on_search).pack(side="left", padx=5)
        ttk.Button(top_frame, text="Clear", command=self.on_clear).pack(side="left", padx=5)

        # --- Properties display ---
        self.props_text = tk.Text(self.root, height=8, width=100)
        self.props_text.pack(padx=10, pady=5)
        self.structure_label = ttk.Label(self.root)
        self.structure_label.pack(pady=5)

        # --- Peak-finding controls ---
        peak_frame = ttk.Frame(self.root)
        peak_frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(peak_frame, text="Peak prominence:").pack(side="left")
        self.prominence_scale = ttk.Scale(peak_frame, from_=0.01, to=0.5, orient="horizontal")
        self.prominence_scale.set(0.05)
        self.prominence_scale.pack(side="left", padx=5, fill="x", expand=True)

        ttk.Button(peak_frame, text="Find Peaks", command=self.on_find_peaks).pack(side="left", padx=5)

        # --- CSV / Save buttons ---
        file_frame = ttk.Frame(self.root)
        file_frame.pack(fill="x", padx=10, pady=5)

        ttk.Button(file_frame, text="Add spectrum from CSV", command=self.on_add_csv).pack(side="left", padx=5)
        ttk.Button(file_frame, text="Save all data", command=self.on_save).pack(side="left", padx=5)

        # --- Plot area ---
        self.figure = Figure(figsize=(7, 4))
        self.ax = self.figure.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.figure, master=self.root)
        self.canvas.get_tk_widget().pack(padx=10, pady=10, fill="both", expand=True)

    def on_search(self):
        name = self.name_entry.get().strip()
        if not name:
            messagebox.showerror("Input error", "Please enter a chemical name.")
            return

        try:
            props = get_properties(name)
            cid = props.get("CID")
            if cid:
                try:
                    img_url = f"https://pubchem.ncbi.nlm.nih.gov/image/imgsrv.fcgi?cid={cid}&t=l"
                    response = requests.get(img_url, timeout=10)
                    image = Image.open(io.BytesIO(response.content))
                    photo = ImageTk.PhotoImage(image)
                    self.structure_label.configure(image=photo)
                    self.structure_label.image = photo  # keep a reference, or Tkinter garbage-collects it
                except Exception as e:
                    print(f"Could not load structure image: {e}")
        except CompoundNotFoundError:
            messagebox.showerror("Not found", f"No compound found for '{name}'.")
            return
        except Exception as e:
            messagebox.showerror("Error", f"Could not fetch properties: {e}")
            return

        cas = props.get("CAS identifier")
        if not cas:
            messagebox.showerror("Error", "No CAS identifier available for this compound.")
            return

        try:
            wavenumbers, absorbance = get_spectra(cas)
        except SpectrumNotFoundError:
            messagebox.showerror("Not found", f"No IR spectrum found for '{name}'.")
            return
        except Exception as e:
            messagebox.showerror("Error", f"Could not fetch spectrum: {e}")
            return

        transmittance = absorbance_to_transmittance(absorbance)

        self.current_wavenumbers = wavenumbers
        self.current_transmittance = transmittance
        self.current_name = name

        # Display properties as text
        self.props_text.delete("1.0", tk.END)
        for key, value in props.items():
            self.props_text.insert(tk.END, f"{key}: {value}\n")

        # Save into the DataFrame
        wavenumbers_str = ";".join(str(w) for w in wavenumbers)
        transmittance_str = ";".join(str(t) for t in transmittance)
        self.data.loc[len(self.data)] = [name, props, wavenumbers_str, transmittance_str]

        self._plot_spectrum()

    def _plot_spectrum(self, peaks=None):
        self.ax.clear()
        self.ax.plot(self.current_wavenumbers, self.current_transmittance)
        self.ax.set_xlabel("Wavenumber (cm-1)")
        self.ax.set_ylabel("Transmittance")
        self.ax.set_title(f"IR spectrum of {self.current_name}")
        self.ax.invert_xaxis()

        if peaks:
            xs = [p[0] for p in peaks]
            ys = [p[1] for p in peaks]
            self.ax.scatter(xs, ys, color="red", zorder=5)

        self.canvas.draw()

    def on_find_peaks(self):
        if self.current_wavenumbers is None:
            messagebox.showerror("Error", "Fetch a spectrum first.")
            return

        prominence = self.prominence_scale.get()
        peaks = find_ir_peaks(self.current_wavenumbers, self.current_transmittance, prominence=prominence)
        self._plot_spectrum(peaks=peaks)

    def on_add_csv(self):
        if self.current_wavenumbers is None:
            messagebox.showerror("Error", "Fetch a spectrum first, so there is a wavenumber grid to match against.")
            return

        path = filedialog.askopenfilename(title="Select CSV", filetypes=[("CSV files", "*.csv")])
        if not path:
            return

        try:
            df = pd.read_csv(path)
            df.columns = ["wavenumber", "transmittance"]
            new_transmittance = interpolate_to_match(
                self.current_wavenumbers, df["wavenumber"].values, df["transmittance"].values
            )
        except Exception as e:
            messagebox.showerror("Error", f"Could not read/process CSV: {e}")
            return

        self.ax.plot(self.current_wavenumbers, new_transmittance, linestyle="--", label="User spectrum")
        self.ax.legend()
        self.canvas.draw()

    def on_clear(self):
        self.ax.clear()
        self.canvas.draw()
        self.props_text.delete("1.0", tk.END)
        self.current_wavenumbers = None
        self.current_transmittance = None
        self.current_name = None

    def on_save(self):
        if self.data.empty:
            messagebox.showerror("Error", "No data to save yet.")
            return

        path = filedialog.asksaveasfilename(
            title="Save data", defaultextension=".csv", filetypes=[("CSV files", "*.csv")]
        )
        if not path:
            return

        try:
            self.data.to_csv(path, index=False)
            messagebox.showinfo("Saved", f"Data saved to {path}")
        except Exception as e:
            messagebox.showerror("Error", f"Could not save: {e}")