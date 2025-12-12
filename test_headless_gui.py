import tkinter as tk
from gui import STIGGui
from stig_parser import parse_stig_xml

root = tk.Tk()
root.withdraw()
app = STIGGui()

rules = parse_stig_xml('sample_stig.xml')
app.rules = rules
app.rule_listbox.delete(0, 'end')
for i, r in enumerate(rules):
    label = f"[{r.get('id')}] {r.get('title') or r.get('description')[:80]}"
    app.rule_listbox.insert('end', label)

# simulate selecting the first rule
app.rule_listbox.selection_set(0)
app.on_select()

children = app.radio_inner.winfo_children()
print('radio_widget_count:', len(children))
for w in children:
    try:
        print(type(w).__name__, w.cget('text'))
    except Exception:
        print(type(w).__name__)

root.destroy()
