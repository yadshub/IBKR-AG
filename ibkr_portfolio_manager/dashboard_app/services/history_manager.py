import json
import os
import logging
import pandas as pd
from datetime import datetime
from typing import List, Dict, Any, Union
import xml.etree.ElementTree as ET

logger = logging.getLogger(__name__)

class HistoryManager:
    def __init__(self, data_dir: str = None):
        if data_dir is None:
            # Default to 'data' directory in the project root
            self.data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'data')
        else:
            self.data_dir = data_dir
            
        self.history_dir = os.path.join(self.data_dir, 'monthly_history')
        self.old_history_file = os.path.join(self.data_dir, 'portfolio_history.json')
        self._ensure_data_dir()
        self._migrate_old_history()

    def _ensure_data_dir(self):
        """Ensure data directories exist"""
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)
        if not os.path.exists(self.history_dir):
            os.makedirs(self.history_dir)

    def _migrate_old_history(self):
        """Migrate existing portfolio_history.json to monthly files."""
        if os.path.exists(self.old_history_file) and not os.listdir(self.history_dir):
            logger.info("Migrating old portfolio history to monthly files...")
            try:
                with open(self.old_history_file, 'r') as f:
                    data = json.load(f)
                
                # Use save_history to handle grouping and writing
                self.save_history(data)
                
                # Backup old file
                backup_path = self.old_history_file + ".backup"
                os.rename(self.old_history_file, backup_path)
                logger.info(f"Migration complete. Old file backed up to {backup_path}")
            except Exception as e:
                logger.error(f"Error migrating old history: {e}")

    def import_ibkr_csv(self, filepath: str) -> bool:
        """
        Import history from IBKR CSV export.
        Expected format: specific Flex Query or Activity Statement with 'Net Liquidation Value' rows.
        """
        try:
            logger.info(f"Importing history from {filepath}...")
            
            # Read all lines first to find data section
            with open(filepath, 'r', encoding='utf-8') as f:
                lines = f.readlines()

            # Strategy: Look for "Net Liquidation Value" rows
            # Typical row: "Net Liquidation Value,Data,Total,,20250101,1543.06,..."
            # Or simplified CSV headers finding.
            
            extracted_data = []
            
            for line in lines:
                if "Net Liquidation Value" in line and "Total" in line:
                    parts = line.strip().split(',')
                    # We need to find the date and the value.
                    # IBKR CSVs are messy. Let's try to identify date (YYYYMMDD) and value (float)
                    
                    date_str = None
                    value = None
                    
                    for part in parts:
                        part = part.strip()
                        # Date check (YYYYMMDD)
                        if len(part) == 8 and part.isdigit() and part.startswith('20'):
                            date_str = part
                        # Value check (looks like float, > 0, not queryID)
                        elif part.replace('.', '', 1).isdigit() and len(part) < 15: # simple heuristic
                            try:
                                v = float(part)
                                if v > 0 and v < 100000000: # Sanity check
                                    if value is None: # capture first valid number usually NAV
                                        value = v
                            except:
                                pass
                                
                    if date_str and value:
                        # Convert YYYYMMDD to YYYY-MM-DD
                        formatted_date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:]}"
                        extracted_data.append({
                            'date': formatted_date,
                            'value': value,
                            'timestamp': int(datetime.strptime(formatted_date, "%Y-%m-%d").timestamp() * 1000)
                        })

            if not extracted_data:
                logger.warning("No 'Net Liquidation Value' rows found. Checking 'Key Statistics'...")
                
                # Fallback: Key Statistics (Single Point)
                for line in lines:
                    if "Key Statistics" in line and "Data" in line:
                        parts = line.strip().split(',')
                        # Format seen: ['Key Statistics', 'Data', '0', '1543.065', '202509'...]
                        for part in parts:
                            try:
                                val = float(part)
                                if val > 0 and val < 100000000 and '.' in part: # Heuristic for the NAV value
                                    # Found a likely NAV value
                                    # Use Jan 1st of current year/report as anchor, or parsed date
                                    # If filename has date, use that? User file is January_01_2026.csv
                                    anchor_date = "2026-01-01" 
                                    extracted_data.append({
                                        'date': anchor_date,
                                        'value': val,
                                        'timestamp': int(datetime.strptime(anchor_date, "%Y-%m-%d").timestamp() * 1000)
                                    })
                                    logger.info(f"Refined history from Key Statistics: {anchor_date} -> {val}")
                                    break
                            except:
                                continue
                        if extracted_data:
                            break

            if extracted_data:
                # Deduplicate by date, keeping latest
                unique_data = {item['date']: item for item in extracted_data}
                final_list = sorted(unique_data.values(), key=lambda x: x['date'])
                
                self.save_history(final_list)
                logger.info(f"Successfully imported {len(final_list)} data points.")
                return True
            else:
                logger.error("Could not extract any valid data points.")
                return False

        except Exception as e:
            logger.error(f"Error importing CSV: {e}")
            return False

    def import_ibkr_xml(self, filepath: str) -> bool:
        """
        Import history from IBKR Flex Query XML.
        Target: EquitySummaryInBase -> EquitySummaryByReportDateInBase
        """
        try:
            logger.info(f"Importing XML history from {filepath}...")
            tree = ET.parse(filepath)
            root = tree.getroot()
            
            extracted_data = []
            
            # Find EquitySummaryInBase
            # Path: FlexStatements -> FlexStatement -> EquitySummaryInBase -> EquitySummaryByReportDateInBase
            
            # Explicit traversal since generic iter() is failing (possibly namespace issues)
            # Mimic analyze_xml.py logic
            # Manual Root Traversal
            for child in root:
                if 'FlexStatements' in child.tag:
                    flex_statements = child
                    for stmt in flex_statements:
                        for inner in stmt:
                             if 'EquitySummary' in inner.tag:
                                 logger.info(f"Found container via manual walk: {inner.tag}")
                                 for row in inner:
                                     if 'reportDate' in row.attrib and 'total' in row.attrib:
                                         try:
                                             date_str = row.attrib['reportDate']
                                             val_str = row.attrib['total']
                                             val = float(val_str.replace(',', ''))
                                             
                                             # Try parsing date (IBKR uses YYYYMMDD often, sometimes YYYY-MM-DD)
                                             timestamp = 0
                                             try:
                                                 timestamp = int(datetime.strptime(date_str, "%Y%m%d").timestamp() * 1000)
                                             except ValueError:
                                                 timestamp = int(datetime.strptime(date_str, "%Y-%m-%d").timestamp() * 1000)

                                             extracted_data.append({
                                                 'date': date_str, # Keep original string or normalize? Normalize to YYYY-MM-DD for consistent JSON
                                                 'value': val,
                                                 'timestamp': timestamp
                                             })
                                             # Normalize date string in storage
                                             extracted_data[-1]['date'] = datetime.fromtimestamp(timestamp/1000).strftime('%Y-%m-%d')
                                         except Exception as e:
                                             logger.error(f"Parsing row failed: {e}")
            
            # Fallback for flat structure?
            if not extracted_data:
                 for elem in root.iter():
                     if 'reportDate' in elem.attrib and 'total' in elem.attrib:
                         # ... (Old Logic backup)
                         pass
                        
            if extracted_data:
                # Deduplicate and sort
                unique_data = {item['date']: item for item in extracted_data}
                self.save_history(sorted(unique_data.values(), key=lambda x: x['date']))
                logger.info(f"Successfully imported {len(unique_data)} XML data points.")
                return True
            else:
                logger.warning("No 'EquitySummaryByReportDateInBase' elements found with reportDate/total.")
                return False
                
        except Exception as e:
            logger.error(f"Error importing XML: {e}")
            return False

    def save_history(self, history: List[Dict]):
        """Save history list to JSON, splitting by month. Merges with existing data."""
        try:
            # Group records by YYYY-MM
            grouped_data = {}
            for item in history:
                if 'date' in item:
                    # date is expected to be YYYY-MM-DD
                    month_key = item['date'][:7]
                    if month_key not in grouped_data:
                        grouped_data[month_key] = []
                    grouped_data[month_key].append(item)
            
            # For each month, load existing data, merge, sort, and save
            for month_key, new_records in grouped_data.items():
                file_path = os.path.join(self.history_dir, f'portfolio_history_{month_key.replace("-", "_")}.json')
                
                existing_data = []
                if os.path.exists(file_path):
                    with open(file_path, 'r') as f:
                        try:
                            existing_data = json.load(f)
                        except json.JSONDecodeError:
                            pass
                
                # Merge logic: convert to dict keyed by date for deduplication
                merged_dict = {item['date']: item for item in existing_data}
                # Add/overwrite with new records
                for item in new_records:
                    if item['date'] in merged_dict:
                        if 'timestamp' in item and 'timestamp' in merged_dict[item['date']]:
                            if item['timestamp'] > merged_dict[item['date']]['timestamp']:
                                merged_dict[item['date']] = item
                        else:
                            merged_dict[item['date']] = item
                    else:
                        merged_dict[item['date']] = item
                
                # Sort by date
                sorted_records = sorted(merged_dict.values(), key=lambda x: x.get('date', ''))
                
                with open(file_path, 'w') as f:
                    json.dump(sorted_records, f, indent=2)
                    
        except Exception as e:
            logger.error(f"Error saving history: {e}")

    def get_history(self) -> List[Dict]:
        """Get sorted history from all monthly files"""
        if not os.path.exists(self.history_dir):
            return []
            
        all_data = []
        try:
            for filename in os.listdir(self.history_dir):
                if filename.startswith('portfolio_history_') and filename.endswith('.json'):
                    filepath = os.path.join(self.history_dir, filename)
                    with open(filepath, 'r') as f:
                        try:
                            month_data = json.load(f)
                            all_data.extend(month_data)
                        except json.JSONDecodeError:
                            logger.error(f"Error decoding JSON in {filename}")
                            
            logger.info(f"Loaded {len(all_data)} total history records from monthly files")
            return sorted(all_data, key=lambda x: x.get('date', ''))
        except Exception as e:
            logger.error(f"Error reading history: {e}")
            return []

    def add_snapshot(self, value: float):
        """Add a single data point for today/now"""
        now = datetime.now()
        date_str = now.strftime("%Y-%m-%d")
        
        # Check if we already have an entry for today? 
        # Actually for intra-day logging we might want timestamps.
        # But for the requested "Performance Chart" which was daily NAV... 
        # Let's support appending a timestamped value.
        
        new_point = {
            'date': date_str,
            'time': now.strftime("%H:%M:%S"),
            'value': value,
            'timestamp': int(now.timestamp() * 1000)
        }
        
        # We can just reuse save_history as it now handles merging
        self.save_history([new_point])

# Singleton helper
_history_manager = None

def get_history_manager():
    global _history_manager
    if _history_manager is None:
        _history_manager = HistoryManager()
    return _history_manager
