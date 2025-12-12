import tkinter as tk
from tkinter import filedialog, messagebox
from stig_parser import parse_stig_xml


class STIGGui:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("ESXi STIG Command Extractor")
        self.root.geometry("900x600")

        top = tk.Frame(self.root)
        top.pack(fill=tk.X, padx=8, pady=6)

        tk.Button(top, text="Open STIG XML", command=self.open_file).pack(side=tk.LEFT)
        tk.Button(top, text="Export Commands", command=self.export_commands).pack(side=tk.LEFT, padx=6)
        tk.Button(top, text="Copy Selected", command=self.copy_selected).pack(side=tk.LEFT)
        tk.Button(top, text="Splitter Options", command=self.open_splitter_options).pack(side=tk.LEFT, padx=6)

        content = tk.Frame(self.root)
        content.pack(fill=tk.BOTH, expand=True, padx=8, pady=6)

        left = tk.Frame(content)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=False)

        tk.Label(left, text="Rules").pack(anchor=tk.W)
        self.rule_listbox = tk.Listbox(left, width=50)
        self.rule_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.rule_listbox.bind("<<ListboxSelect>>", self.on_select)
        lb_scroll = tk.Scrollbar(left, orient=tk.VERTICAL, command=self.rule_listbox.yview)
        lb_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.rule_listbox.config(yscrollcommand=lb_scroll.set)

        right = tk.Frame(content)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        tk.Label(right, text="Fix / Commands").pack(anchor=tk.W)
        self.text = tk.Text(right)
        self.text.pack(fill=tk.BOTH, expand=True)

        # Scrollable area to hold radio buttons for commands
        self.radio_container = tk.Frame(right)
        self.radio_container.pack(fill=tk.BOTH, expand=False, pady=6)

        self.radio_canvas = tk.Canvas(self.radio_container, height=120)
        self.radio_scroll = tk.Scrollbar(self.radio_container, orient=tk.VERTICAL, command=self.radio_canvas.yview)
        self.radio_inner = tk.Frame(self.radio_canvas)
        self.radio_inner.bind(
            "<Configure>", lambda e: self.radio_canvas.configure(scrollregion=self.radio_canvas.bbox("all"))
        )
        self.radio_canvas.create_window((0, 0), window=self.radio_inner, anchor='nw')
        self.radio_canvas.configure(yscrollcommand=self.radio_scroll.set)
        self.radio_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.radio_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.selected_command = tk.StringVar()

        self.status = tk.Label(self.root, text="Ready", anchor=tk.W)
        self.status.pack(fill=tk.X)

        self.rules = []
        # Splitter options (user-configurable)
        self.split_on_semicolon = True
        self.split_on_newline = True
        self.handle_backslash = True
        self.respect_quotes = True

    def set_status(self, txt):
        self.status.config(text=txt)

    def open_file(self):
        path = filedialog.askopenfilename(title="Open STIG XML", filetypes=[("XML files", "*.xml"), ("All files", "*")])
        if not path:
            return
        try:
            self.set_status(f"Parsing {path} ...")
            rules = parse_stig_xml(path,
                                   split_on_semicolon=self.split_on_semicolon,
                                   split_on_newline=self.split_on_newline,
                                   handle_backslash=self.handle_backslash,
                                   respect_quotes=self.respect_quotes)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to parse XML: {e}")
            self.set_status("Error parsing file")
            return

        self.rules = rules
        self.rule_listbox.delete(0, tk.END)
        for i, r in enumerate(rules):
            label = f"[{r.get('id')}] {r.get('title') or r.get('description')[:80]}"
            self.rule_listbox.insert(tk.END, label)

        self.set_status(f"Loaded {len(rules)} rules from {path}")

    def on_select(self, event=None):
        sel = self.rule_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        r = self.rules[idx]
        self.text.delete("1.0", tk.END)
        parts = []
        if r.get("id"):
            parts.append(f"ID: {r.get('id')}")
        if r.get("title"):
            parts.append(f"Title: {r.get('title')}")
        if r.get("description"):
            parts.append(f"Description:\n{r.get('description')}")
        if r.get("fix_texts"):
            parts.append("\nCommands / Fix Texts:\n")
            for f in r.get("fix_texts"):
                parts.append(f + "\n---\n")
        self.text.insert(tk.END, "\n".join(parts))

        # Build radio buttons for each command inside the scrollable inner frame
        for w in self.radio_inner.winfo_children():
            w.destroy()
        fixes = r.get('fix_texts') or []
        if fixes:
            tk.Label(self.radio_inner, text="Select command:").pack(anchor=tk.W)
            for i, cmd in enumerate(fixes):
                rb = tk.Radiobutton(self.radio_inner,
                                    text=cmd,
                                    variable=self.selected_command,
                                    value=cmd,
                                    anchor='w',
                                    justify='left',
                                    wraplength=700)
                rb.pack(fill=tk.X, anchor=tk.W, padx=2, pady=1)
                if i == 0:
                    self.selected_command.set(cmd)
        else:
            self.selected_command.set('')
        self.text.insert(tk.END, "\n".join(parts))

    def copy_selected(self):
        sel = self.selected_command.get().strip()
        if sel:
            self.root.clipboard_clear()
            self.root.clipboard_append(sel)
            self.set_status("Selected command copied to clipboard")
            return

        txt = self.text.get("1.0", tk.END).strip()
        if not txt:
            messagebox.showinfo("Nothing to copy", "No commands selected to copy")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(txt)
        self.set_status("Copied text to clipboard")

    def open_splitter_options(self):
        dlg = tk.Toplevel(self.root)
        dlg.title('Splitter Options')
        dlg.geometry('360x160')

        sem_var = tk.IntVar(value=1 if self.split_on_semicolon else 0)
        nl_var = tk.IntVar(value=1 if self.split_on_newline else 0)
        bs_var = tk.IntVar(value=1 if self.handle_backslash else 0)
        rq_var = tk.IntVar(value=1 if self.respect_quotes else 0)

        tk.Checkbutton(dlg, text='Split on semicolons', variable=sem_var).pack(anchor=tk.W, padx=8, pady=4)
        tk.Checkbutton(dlg, text='Split on newlines', variable=nl_var).pack(anchor=tk.W, padx=8, pady=4)
        tk.Checkbutton(dlg, text='Handle backslash continuation', variable=bs_var).pack(anchor=tk.W, padx=8, pady=4)
        tk.Checkbutton(dlg, text='Respect quotes when splitting', variable=rq_var).pack(anchor=tk.W, padx=8, pady=4)

        def save_and_close():
            self.split_on_semicolon = bool(sem_var.get())
            self.split_on_newline = bool(nl_var.get())
            self.handle_backslash = bool(bs_var.get())
            self.respect_quotes = bool(rq_var.get())
            dlg.destroy()

        tk.Button(dlg, text='Save', command=save_and_close).pack(pady=8)

    def export_commands(self):
        if not self.rules:
            messagebox.showinfo("No data", "No STIG rules loaded")
            return
        path = filedialog.asksaveasfilename(title="Export commands", defaultextension=".txt", filetypes=[("Text files", "*.txt")])
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                for r in self.rules:
                    f.write(f"ID: {r.get('id')}\n")
                    f.write(f"Title: {r.get('title')}\n")
                    if r.get('fix_texts'):
                        for cmd in r.get('fix_texts'):
                            f.write(cmd + "\n")
                    f.write("\n---\n\n")
            self.set_status(f"Exported commands to {path}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save file: {e}")

    def run(self):
        self.root.mainloop()


def launch():
    app = STIGGui()
    app.run()


if __name__ == "__main__":
    launch()
