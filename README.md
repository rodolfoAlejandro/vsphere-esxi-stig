# vsphere-esxi-stig
This program is for implementing the STIG on ESXI

Usage:

 - Run the GUI:

```bash
python main.py
```

 - In the GUI click "Open STIG XML" and select the DISA STIG XML file. The tool will list rules and any extracted fix commands (for ESXi). You can copy selected commands or export them to a text file.

Notes:

- The parser looks for common "fix" elements in the XML and also heuristically extracts lines containing typical ESXi CLI keywords like `esxcli` and `vim-cmd`.
- This is a helper to extract commands only; apply commands on ESXi hosts manually or via your orchestration tooling.
