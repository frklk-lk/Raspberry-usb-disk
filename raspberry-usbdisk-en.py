"""
================================================================================
USB Device Viewer & Raspberry Pi Quirk Applier
================================================================================

Version: 3.6

Author: Francesco Lecchi
Company: LIT Lecchi Impianti Tecnologici
Website: https://www.lecchiimpianti.it

--------------------------------------------------------------------------------
AI SUPPORT DISCLOSURE:
This Python script was developed with support from Google's 
Gemini Pro AI. The core logic, WMI integration, UI layout with Tkinter, 
and iterative debugging were a collaborative effort between the human 
author (Francesco Lecchi) and the AI assistant.
--------------------------------------------------------------------------------

DISCLAIMER OF WARRANTY (AS-IS):
This software is provided 'as-is', without any express or implied
warranty. The author and/or AI assistant provide this code for 
educational and experimental use only.

LIMITATION OF LIABILITY:
In no event will the authors (human or AI) be held liable for any damages
arising from the use of this software. This includes, but is not limited 
to, data loss, hardware damage (e.g., to Raspberry Pi, USB drives, or
host computer), or system instability, even if advised of the 
possibility of such damage. USE AT YOUR OWN RISK.

--------------------------------------------------------------------------------

OPEN SOURCE LICENSE (Zlib-style):
This software is provided 'as-is', without any express or implied
warranty. In no event will the authors be held liable for any damages
arising from the use of this software.

Permission is granted to anyone to use this software for any purpose,
including commercial applications, and to alter it and redistribute it
freely, subject to the following restrictions:

1. The origin of this software must not be misrepresented; you must not
   claim that you wrote the original software. If you use this software
   in a product, an acknowledgment in the product documentation would be
   appreciated but is not required.
2. Altered source versions must be plainly marked as such, and must not be
   misrepresented as being the original software.
3. This notice may not be removed or altered from any source distribution.
================================================================================
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, filedialog, messagebox
import wmi
import re
import os
import sys

class USBStorageViewer:
    def __init__(self, root):
        self.root = root
        # Title updated to v3.5
        self.root.title("USB Device Viewer & Pi Quirks Editor (v3.5 - English)")
        self.root.geometry("900x750")

        self.previous_devices = {}
        self.current_devices = {}
        self.selected_file_path = tk.StringVar(value="")
        self.selected_device_vid_pid = None

        main_frame = ttk.Frame(root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(4, weight=1) # Treeview row
        main_frame.rowconfigure(7, weight=1) # Details row

        # --- Buttons and Count ---
        btn_frame = ttk.Frame(main_frame)
        btn_frame.grid(row=0, column=0, pady=(0, 10), sticky=tk.W)
        refresh_btn = ttk.Button(btn_frame, text="🔄 Refresh Devices", command=self.refresh_devices)
        refresh_btn.pack(side=tk.LEFT, padx=5)
        clear_btn = ttk.Button(btn_frame, text="🗑️ Clear Reference", command=self.clear_reference)
        clear_btn.pack(side=tk.LEFT, padx=5)
        self.count_label = ttk.Label(btn_frame, text="Devices: 0")
        self.count_label.pack(side=tk.LEFT, padx=20)

        # --- Color Legend ---
        legend_frame = ttk.Frame(main_frame)
        legend_frame.grid(row=1, column=0, pady=(0, 10), sticky=tk.W)
        ttk.Label(legend_frame, text="Legend:", font=('Arial', 9, 'bold')).pack(side=tk.LEFT, padx=5)
        # Green
        added_canvas = tk.Canvas(legend_frame, width=15, height=15, bg='#90EE90', highlightthickness=1)
        added_canvas.pack(side=tk.LEFT, padx=(10, 2))
        ttk.Label(legend_frame, text="Added").pack(side=tk.LEFT, padx=(0, 15))
        # Pink
        removed_canvas = tk.Canvas(legend_frame, width=15, height=15, bg='#FFB6C6', highlightthickness=1)
        removed_canvas.pack(side=tk.LEFT, padx=2)
        ttk.Label(legend_frame, text="Removed").pack(side=tk.LEFT, padx=(0, 15))
        # Gold
        storage_color = 'gold' 
        storage_canvas = tk.Canvas(legend_frame, width=15, height=15, bg=storage_color, highlightthickness=1)
        storage_canvas.pack(side=tk.LEFT, padx=(10, 2))
        ttk.Label(legend_frame, text="Storage/Disk (*)").pack(side=tk.LEFT, padx=(0, 15))
        # White
        normal_canvas = tk.Canvas(legend_frame, width=15, height=15, bg='white', highlightthickness=1)
        normal_canvas.pack(side=tk.LEFT, padx=2)
        ttk.Label(legend_frame, text="Other/Unchanged").pack(side=tk.LEFT)

        # --- Treeview Frame ---
        tree_label = ttk.Label(main_frame, text="Detected USB Devices:", font=('Arial', 10, 'bold'))
        tree_label.grid(row=3, column=0, pady=(10, 5), sticky=tk.W)
        tree_frame = ttk.Frame(main_frame)
        tree_frame.grid(row=4, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        tree_frame.columnconfigure(0, weight=1)
        tree_frame.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(tree_frame, columns=('VID', 'PID', 'Type', 'Name'), show='tree headings', height=8)
        self.tree.heading('#0', text='Device')
        self.tree.heading('VID', text='VID'); self.tree.heading('PID', text='PID')
        self.tree.heading('Type', text='Type'); self.tree.heading('Name', text='Name/Description')
        self.tree.column('#0', width=150); self.tree.column('VID', width=80)
        self.tree.column('PID', width=80); self.tree.column('Type', width=120)
        self.tree.column('Name', width=350)
        
        # Configure Color Tags
        self.tree.tag_configure('added', background='#90EE90')
        self.tree.tag_configure('removed', background='#FFB6C6')
        self.tree.tag_configure('normal', background='white')
        self.tree.tag_configure('storage_device', background=storage_color)

        scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S)) 
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.tree.bind('<<TreeviewSelect>>', self.on_select)
        self.device_details = {}

        # --- File Selection Frame ---
        file_frame = ttk.LabelFrame(main_frame, text=" Modify /boot/cmdline.txt File ", padding="10")
        file_frame.grid(row=5, column=0, pady=(15, 10), sticky=(tk.W, tk.E))
        file_frame.columnconfigure(1, weight=1)
        file_label = ttk.Label(file_frame, text="Selected File:")
        file_label.grid(row=0, column=0, padx=(0, 5), sticky=tk.W)
        file_entry = ttk.Entry(file_frame, textvariable=self.selected_file_path, state="readonly", width=70)
        file_entry.grid(row=0, column=1, sticky=(tk.W, tk.E))
        browse_btn = ttk.Button(file_frame, text="📂 Browse...", command=self.browse_file)
        browse_btn.grid(row=0, column=2, padx=(5, 0))
        apply_btn = ttk.Button(file_frame, text="⚡ Apply Modification to Selected File", command=self.apply_modification, style="Accent.TButton")
        apply_btn.grid(row=1, column=0, columnspan=3, pady=(10, 0), sticky=(tk.W, tk.E))
        style = ttk.Style()
        style.configure("Accent.TButton", font=('Arial', 10, 'bold'), foreground='black', background='#90EE90')

        # --- Details Area ---
        details_label = ttk.Label(main_frame, text="Device Details / Action Log:", font=('Arial', 10, 'bold'))
        details_label.grid(row=6, column=0, pady=(10, 5), sticky=tk.W)
        self.details_text = scrolledtext.ScrolledText(main_frame, height=10, wrap=tk.WORD)
        self.details_text.grid(row=7, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # --- Initial Load ---
        self.refresh_devices()

    # --- WMI and helper functions ---
    def extract_vid_pid(self, device_id):
        if not device_id: return "N/A", "N/A"
        vid_match = re.search(r'VID[_&]([0-9A-F]{4})', device_id, re.IGNORECASE)
        pid_match = re.search(r'PID[_&]([0-9A-F]{4})', device_id, re.IGNORECASE)
        vid = vid_match.group(1).upper() if vid_match else "N/A"
        pid = pid_match.group(1).upper() if pid_match else "N/A"
        return vid, pid

    def get_all_usb_devices(self):
        c = wmi.WMI()
        devices = {}
        try:
            # 1. Query Win32_USBControllerDevice (Hubs and dependents)
            for controller in c.Win32_USBControllerDevice():
                try:
                    dependent = controller.Dependent
                    if dependent and hasattr(dependent, 'PNPDeviceID'):
                        pnp_id = dependent.PNPDeviceID
                        if pnp_id:
                            vid, pid = self.extract_vid_pid(pnp_id)
                            if vid != "N/A" or pid != "N/A":
                                device_info = {
                                    'Name': getattr(dependent, 'Name', 'N/A') or getattr(dependent, 'Caption', 'N/A') or getattr(dependent, 'Description', 'USB Device'),
                                    'VID': vid, 'PID': pid, 'DeviceID': getattr(dependent, 'DeviceID', 'N/A'),
                                    'PNPDeviceID': pnp_id, 'Manufacturer': getattr(dependent, 'Manufacturer', 'N/A'),
                                    'Status': getattr(dependent, 'Status', 'N/A'), 'Class': getattr(dependent, 'PNPClass', 'N/A'),
                                    'Service': getattr(dependent, 'Service', 'N/A'),
                                    'Type': self.determine_device_type(pnp_id, getattr(dependent, 'Name', ''), getattr(dependent, 'PNPClass', '')),
                                    'HardwareID': str(getattr(dependent, 'HardwareID', [])),
                                    'CompatibleID': str(getattr(dependent, 'CompatibleID', []))
                                }
                                devices[pnp_id] = device_info
                except Exception: 
                    continue # Ignore errors on individual device enumeration
            
            # 2. Query Win32_DiskDrive (for USB disks that might be missed)
            for disk in c.Win32_DiskDrive():
                try:
                    pnp_id = disk.PNPDeviceID
                    if pnp_id and 'USB' in str(pnp_id) and pnp_id not in devices:
                        vid, pid = self.extract_vid_pid(pnp_id)
                        if vid != "N/A" or pid != "N/A":
                            device_info = {
                                'Name': disk.Caption or disk.Model or "USB Disk",
                                'VID': vid, 'PID': pid, 'DeviceID': disk.DeviceID, 'PNPDeviceID': pnp_id,
                                'Manufacturer': disk.Manufacturer if disk.Manufacturer else "N/A",
                                'Status': disk.Status, 'Class': 'DiskDrive', 'Service': 'disk',
                                'Type': 'Storage/Disk', # Forced, as it comes from Win32_DiskDrive
                                'Size': disk.Size, 'InterfaceType': disk.InterfaceType,
                                'MediaType': disk.MediaType, 'Partitions': disk.Partitions,
                                'SerialNumber': disk.SerialNumber if disk.SerialNumber else "N/A"
                            }
                            devices[pnp_id] = device_info
                except Exception: 
                    continue # Ignore errors on individual disk enumeration
                    
        except Exception as e:
            if "RPC" in str(e): 
                self.log_action("ERROR: Run as Administrator to access WMI.")
            else: 
                self.log_action(f"WMI Error: {e}")
        return devices

    def determine_device_type(self, pnp_id, name, pnp_class):
        # (Improved storage detection logic)
        pnp_upper = str(pnp_id).upper()
        name_upper = str(name).upper()
        class_upper = str(pnp_class).upper() 
        
        # Broader criteria for storage
        storage_keywords_pnp = ['USBSTOR', 'DISK', 'UAS', 'SATA', 'NVME', 'SCSI']
        storage_keywords_name = ['STORAGE', 'SSD', 'HDD']
        storage_classes = ['SCSIADAPTER', 'DISKDRIVE']
        
        if any(keyword in pnp_upper for keyword in storage_keywords_pnp) or \
           any(keyword in name_upper for keyword in storage_keywords_name) or \
           any(keyword in class_upper for keyword in storage_classes):
            return 'Storage/Disk' # Found!
        
        # Other classifications
        elif 'HID' in pnp_upper or 'MOUSE' in name_upper or 'KEYBOARD' in name_upper: return 'HID (Input Device)'
        elif 'VID_' in pnp_upper and 'PID_' in pnp_upper:
            if 'HUB' in name_upper: return 'USB Hub'
            elif 'COMPOSITE' in name_upper: return 'Composite Device'
            elif 'AUDIO' in name_upper: return 'Audio Device'
            elif 'VIDEO' in name_upper or 'CAMERA' in name_upper: return 'Video/Camera'
            elif 'PRINTER' in name_upper: return 'Printer'
            elif 'SERIAL' in name_upper or 'COM' in name_upper : return 'Serial/COM Port'
            elif 'BLUETOOTH' in name_upper: return 'Bluetooth Adapter'
            else: return 'USB Device'
        else: return 'Unknown'

    def clear_reference(self):
        self.previous_devices.clear()
        self.refresh_devices()
        self.log_action("✓ Reference list cleared. Next refresh will build a new reference.")

    def compare_device_lists(self):
        if not self.previous_devices: return set(), set()
        prev_keys = set(self.previous_devices.keys())
        curr_keys = set(self.current_devices.keys())
        added = curr_keys - prev_keys
        removed = prev_keys - curr_keys
        return added, removed

    def refresh_devices(self):
        # (v3.2 Tag Priority Logic)
        
        if self.current_devices: self.previous_devices = self.current_devices.copy()
        for item in self.tree.get_children(): self.tree.delete(item)
        self.device_details.clear()
        self.current_devices = self.get_all_usb_devices()
        self.selected_device_vid_pid = None

        if not self.current_devices:
            self.log_action("No USB devices detected.")
            self.count_label.config(text="Devices: 0")
            return

        added_pnp_ids, removed_pnp_ids = self.compare_device_lists()
        devices_list = list(self.current_devices.values())
        devices_list.sort(key=lambda x: (x['Type'], x['Name']))

        for idx, device in enumerate(devices_list):
            pnp_id = device['PNPDeviceID']
            tags_list = [] 
            prefix = ""
            storage_marker = ""

            # Tagging logic:
            # 1. Check for Added/Removed (highest priority)
            if pnp_id in added_pnp_ids:
                tags_list.append('added')
                prefix = "➕ "
            elif pnp_id in removed_pnp_ids: # Should not happen here
                 tags_list.append('removed')
                 prefix = "➖ "

            # 2. Check for Storage (second priority)
            if device['Type'] == 'Storage/Disk':
                storage_marker = "* " 
                # Add 'storage_device' tag only if not 'added'
                # (to avoid color conflict, 'added' (green) wins over 'storage' (gold))
                if 'added' not in tags_list:
                    tags_list.append('storage_device')
            
            # 3. If NO other color tag applied, use 'normal'
            if not tags_list:
                tags_list.append('normal')

            item_id = self.tree.insert('', tk.END, 
                                       text=f"{prefix}{storage_marker}USB #{idx + 1}",
                                       values=(device['VID'], device['PID'], device['Type'], device['Name']),
                                       tags=tuple(tags_list)) 
            self.device_details[item_id] = device

        # Logic to display removed devices
        if removed_pnp_ids:
            removed_list = [self.previous_devices[pnp_id] for pnp_id in removed_pnp_ids]
            removed_list.sort(key=lambda x: (x['Type'], x['Name']))
            
            for idx, device in enumerate(removed_list):
                tags_list_removed = ['removed'] # 'removed' tag always has priority
                storage_marker = ""
                if device['Type'] == 'Storage/Disk':
                    storage_marker = "* " 

                item_id = self.tree.insert('', tk.END, 
                                           text=f"➖ {storage_marker}REMOVED #{idx + 1}",
                                           values=(device['VID'], device['PID'], device['Type'], device['Name'] + " [NO LONGER CONNECTED]"),
                                           tags=tuple(tags_list_removed))
                self.device_details[item_id] = device

        # Update counter and log
        status_text = f"Devices: {len(self.current_devices)}"
        if added_pnp_ids: status_text += f" | ➕ Added: {len(added_pnp_ids)}"
        if removed_pnp_ids: status_text += f" | ➖ Removed: {len(removed_pnp_ids)}"
        self.count_label.config(text=status_text)
        if added_pnp_ids or removed_pnp_ids:
            self.log_action(f"Change detected: {len(added_pnp_ids)} added, {len(removed_pnp_ids)} removed.")
        else:
             self.log_action(f"Scan complete. Found {len(self.current_devices)} devices.")

    def on_select(self, event):
        selection = self.tree.selection()
        if not selection: self.selected_device_vid_pid = None; return
        item_id = selection[0]
        device = self.device_details.get(item_id)
        if not device: self.selected_device_vid_pid = None; return
        
        self.selected_device_vid_pid = (device.get('VID'), device.get('PID'))
        self.details_text.delete('1.0', tk.END)
        details = f"════ DETAILS ════\n"
        details += f"VID: {device['VID']}\nPID: {device['PID']}\n"
        details += f"Name: {device['Name']}\nType: {device['Type']}\nManufacturer: {device['Manufacturer']}\n"
        details += f"Service: {device['Service']}\nClass: {device['Class']}\nStatus: {device['Status']}\n"
        details += f"DeviceID: {device['DeviceID']}\nPNPDeviceID: {device['PNPDeviceID']}\n"
        if 'Size' in device: details += f"Size: {self.format_size(device.get('Size', 'N/A'))}\n"
        if device.get('HardwareID') != '[]': details += f"Hardware IDs: {device['HardwareID']}\n"
        if device.get('CompatibleID') != '[]': details += f"Compatible IDs: {device['CompatibleID']}\n"
        details += "═══════════════════"
        self.details_text.insert('1.0', details)

    def format_size(self, size):
        if size == "N/A" or not size: return "N/A"
        try:
            size_bytes = int(size)
            if size_bytes == 0: return "0 Bytes"
            size_gb = size_bytes / (1024**3)
            if size_gb < 1024: return f"{size_gb:.2f} GB"
            else: size_tb = size_gb / 1024; return f"{size_tb:.2f} TB"
        except: return str(size)

    def browse_file(self):
        # Try to find the boot drive (common for Pi)
        initial_dir = "C:/"
        if os.name == 'nt':
            for drive in [f"{d}:\\" for d in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"]:
                if os.path.isdir(drive):
                    try:
                        # Look for a common Pi boot file
                        if 'cmdline.txt' in os.listdir(drive): 
                            initial_dir = drive
                            break
                    except PermissionError: 
                        continue # Skip drives we can't read
        path = filedialog.askopenfilename(initialdir=initial_dir, title="Select cmdline.txt",
                                          filetypes=(("Text files", "cmdline.txt"), ("All files", "*.*")))
        if path:
            self.selected_file_path.set(path); self.log_action(f"File selected: {path}")

    def apply_modification(self):
        file_path = self.selected_file_path.get()
        if not file_path: 
            messagebox.showerror("Error", "No file selected."); return
        if not self.selected_device_vid_pid or self.selected_device_vid_pid == ("N/A", "N/A"):
             messagebox.showerror("Error", "No valid USB device selected."); return
        
        vid, pid = self.selected_device_vid_pid
        vid_lower = vid.lower(); pid_lower = pid.lower()
        quirk_string = f"usb-storage.quirks={vid_lower}:{pid_lower}:u"
        
        confirm = messagebox.askyesno("Confirm Modification", 
                                      f"You are about to modify:\n{file_path}\n\n"
                                      f"Adding:\n{quirk_string}\n\nProceed?")
        if confirm:
            self.log_action(f"Applying modification for {vid}:{pid}..."); 
            status_message = self.modify_cmdline_backend(file_path, vid_lower, pid_lower)
            self.log_action(status_message)
            if "✅" in status_message: 
                messagebox.showinfo("Success", status_message)
            else: 
                messagebox.showerror("Error", status_message)

    def modify_cmdline_backend(self, file_path, vid, pid):
        quirk_string = f"usb-storage.quirks={vid}:{pid}:u"
        try:
            if not file_path or not os.path.exists(file_path): 
                return f"❌ ERROR: File path is not valid."
            
            with open(file_path, "r") as f: 
                original_line = f.read().strip()
            
            if quirk_string in original_line: 
                return f"👍 The quirk '{quirk_string}' is already present."
            
            # Create backup
            backup_path = file_path + ".bak"
            with open(backup_path, "w") as f_bak: 
                f_bak.write(original_line)
            
            # Write new file
            new_line = f"{original_line} {quirk_string}"
            with open(file_path, "w") as f: 
                f.write(new_line)
            
            return f"✅ Modification complete!\nFile '{os.path.basename(file_path)}' updated.\nBackup: '{os.path.basename(backup_path)}'."
        except PermissionError: 
            return f"❌ ERROR: Permission denied. Make sure you have write access to the file."
        except Exception as e: 
            return f"❌ CRITICAL ERROR: {e}"

    def log_action(self, message):
        self.details_text.delete('1.0', tk.END)
        self.details_text.insert('1.0', message) # Corrected '1.0' (zero)

def main():
    is_admin = False
    try: 
        is_admin = os.getuid() == 0 # Linux/macOS
    except AttributeError: # Windows
        try:
            import ctypes
            is_admin = ctypes.windll.shell32.IsUserAnAdmin() != 0
        except Exception:
            is_admin = False # Fallback
            
    if not is_admin:
        # Show warning before main root window is created
        root_msg = tk.Tk()
        root_msg.withdraw()
        messagebox.showwarning("Permissions Required", "Run as Administrator for best results (WMI access).")
        root_msg.destroy()

    root = tk.Tk()
    app = USBStorageViewer(root)
    root.mainloop()

if __name__ == "__main__":
    # Ensure WMI is installed
    try: 
        import wmi
    except ImportError:
        print("Error: 'wmi' library not found. Please install it with: pip install wmi")
        sys.exit(1)
    main()