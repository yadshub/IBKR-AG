#!/usr/bin/env python3
"""
IBKR Portfolio Export Manager
Handles portfolio data export in multiple formats (JSON, CSV, Excel)
with compression, retention management, and automated scheduling.
"""

import copy
import os
import json
import csv
import zipfile
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
import logging
from pathlib import Path
import schedule
import time
import threading

from config import EXPORT_CONFIG
from .storage import EXPORTS_DIR
from .portfolio_schema import get_security_info
from .swiss_strategy import SwissInvestmentStrategy
from .swiss_market_data import SwissMarketDataHandler

logger = logging.getLogger(__name__)


class PortfolioExportManager:
    """Manages portfolio data exports in various formats"""
    
    def __init__(self, export_config: Dict[str, Any] = None):
        """Initialize export manager with configuration"""
        self.config = export_config or EXPORT_CONFIG
        configured_dir = Path(self.config.get('export_directory', 'exports'))
        self.export_dir = configured_dir if configured_dir.is_absolute() else EXPORTS_DIR
        self.export_dir.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories for different formats
        for format_type in ['json', 'csv', 'excel']:
            (self.export_dir / format_type).mkdir(exist_ok=True)
        
        # Track automated export scheduler (instance-scoped, never wipes global schedule)
        self.scheduler = schedule.Scheduler()
        self.scheduler_running = False
        self.scheduler_thread = None
        
        # Initialize Swiss components for enhanced exports
        self.swiss_strategy = SwissInvestmentStrategy()
        self.swiss_market = SwissMarketDataHandler()
        
        logger.info(f"Export manager initialized with directory: {self.export_dir}")
        logger.info("Swiss investment strategy components loaded for enhanced exports")

    def export_portfolio_data(self, 
                            portfolio_data: Dict[str, Any], 
                            export_format: str = 'json',
                            custom_filename: Optional[str] = None,
                            compress: bool = None) -> Dict[str, Any]:
        """
        Export portfolio data in specified format
        
        Args:
            portfolio_data: Portfolio data dictionary
            export_format: 'json', 'csv', or 'excel'
            custom_filename: Optional custom filename
            compress: Override compression setting
            
        Returns:
            Dictionary with export results
        """
        try:
            # Use config compression setting if not specified
            if compress is None:
                compress = self.config.get('compress_exports', True)
            
            # Enrich with Swiss data before export
            enriched_data = self._enrich_with_swiss_data(portfolio_data)
            
            # Generate timestamp and sanitized filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            if not custom_filename:
                base_filename = f"portfolio_export_{timestamp}"
            else:
                sanitized = Path(str(custom_filename)).name
                if not sanitized or sanitized in ('.', '..'):
                    raise ValueError(f"Invalid custom filename: {custom_filename!r}")
                base_filename = sanitized
            
            # Export based on format
            if export_format.lower() == 'json':
                result = self._export_json(enriched_data, base_filename, compress)
            elif export_format.lower() == 'csv':
                result = self._export_csv(enriched_data, base_filename, compress)
            elif export_format.lower() == 'excel':
                result = self._export_excel(enriched_data, base_filename, compress)
            else:
                raise ValueError(f"Unsupported export format: {export_format}")
            
            # Clean up old files if retention is configured
            if self.config.get('retention_days', 0) > 0:
                self._cleanup_old_exports()
            
            logger.info(f"Portfolio export completed: {result['filename']}")
            return result
            
        except Exception as e:
            logger.error(f"Export failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }

    def _export_json(self, data: Dict[str, Any], base_filename: str, compress: bool) -> Dict[str, Any]:
        """Export data as JSON"""
        filename = f"{base_filename}.json"
        filepath = self.export_dir / 'json' / filename
        
        # Prepare export data with metadata
        export_data = {
            'export_metadata': {
                'timestamp': datetime.now().isoformat(),
                'format': 'json',
                'version': '1.0',
                'exported_by': 'IBKR Portfolio Dashboard'
            },
            'portfolio_data': data
        }
        
        # Write JSON file
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False, default=str)
        
        file_size = filepath.stat().st_size
        
        # Compress if requested
        if compress:
            zip_filepath = filepath.with_suffix('.json.zip')
            with zipfile.ZipFile(zip_filepath, 'w', zipfile.ZIP_DEFLATED) as zipf:
                zipf.write(filepath, filename)
            
            # Remove original file and use compressed
            filepath.unlink()
            filepath = zip_filepath
            filename = zip_filepath.name
            compressed_size = zip_filepath.stat().st_size
        else:
            compressed_size = file_size
        
        return {
            'success': True,
            'filename': filename,
            'filepath': str(filepath),
            'format': 'json',
            'file_size_bytes': file_size,
            'compressed_size_bytes': compressed_size,
            'compression_ratio': f"{(1 - compressed_size/file_size)*100:.1f}%" if (compress and file_size > 0) else "0%",
            'timestamp': datetime.now().isoformat()
        }

    def _export_csv(self, data: Dict[str, Any], base_filename: str, compress: bool) -> Dict[str, Any]:
        """Export data as CSV files"""
        csv_dir = self.export_dir / 'csv' / base_filename
        csv_dir.mkdir(exist_ok=True)
        
        files_created = []
        total_size = 0
        
        # Export account summary
        if 'account' in data:
            account_file = csv_dir / 'account_summary.csv'
            account_data = data['account']
            
            with open(account_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Metric', 'Value'])
                for key, value in account_data.items():
                    writer.writerow([key, value])
            
            files_created.append(account_file)
            total_size += account_file.stat().st_size
        
        # Export positions
        if 'positions' in data and data['positions']:
            positions_file = csv_dir / 'positions.csv'
            positions_df = pd.DataFrame(data['positions'])
            positions_df.to_csv(positions_file, index=False, encoding='utf-8')
            
            files_created.append(positions_file)
            total_size += positions_file.stat().st_size
        
        # Export AI recommendations if available
        if 'ai_advisor' in data:
            ai_data = data['ai_advisor']
            
            # Basic AI recommendations
            ai_file = csv_dir / 'ai_recommendations.csv'
            with open(ai_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                
                # Portfolio health scores
                if 'portfolio_health' in ai_data:
                    writer.writerow(['Portfolio Health Metrics'])
                    writer.writerow(['Metric', 'Score'])
                    for key, value in ai_data['portfolio_health'].items():
                        writer.writerow([key.replace('_', ' ').title(), value])
                    writer.writerow([])  # Empty row
                
                # Basic recommendations
                if 'recommendations' in ai_data:
                    writer.writerow(['AI Recommendations'])
                    writer.writerow(['Recommendation'])
                    for rec in ai_data['recommendations']:
                        writer.writerow([rec])
            
            files_created.append(ai_file)
            total_size += ai_file.stat().st_size
            
            # Detailed investment recommendations
            if 'detailed_investment_recommendations' in ai_data:
                detailed_recs_file = csv_dir / 'detailed_investment_recommendations.csv'
                detailed_recs = ai_data['detailed_investment_recommendations']
                
                if detailed_recs:
                    # Create DataFrame for better CSV export
                    recs_df = pd.DataFrame(detailed_recs)
                    recs_df.to_csv(detailed_recs_file, index=False, encoding='utf-8')
                    
                    files_created.append(detailed_recs_file)
                    total_size += detailed_recs_file.stat().st_size
            
            # AI Investment Recommendations (separate from detailed ones)
            if 'investment_recommendations' in ai_data:
                inv_recs_file = csv_dir / 'ai_investment_recommendations.csv'
                inv_recs = ai_data['investment_recommendations']
                
                if inv_recs:
                    # Create DataFrame for better CSV export
                    inv_recs_df = pd.DataFrame(inv_recs)
                    inv_recs_df.to_csv(inv_recs_file, index=False, encoding='utf-8')
                    
                    files_created.append(inv_recs_file)
                    total_size += inv_recs_file.stat().st_size
            
            # Market analysis
            if 'market_analysis' in ai_data:
                market_file = csv_dir / 'market_analysis.csv'
                market_data = ai_data['market_analysis']
                
                with open(market_file, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(['Market Analysis'])
                    writer.writerow(['Category', 'Details'])
                    
                    if 'current_market_sentiment' in market_data:
                        writer.writerow(['Market Sentiment', market_data['current_market_sentiment']])
                    
                    if 'market_outlook' in market_data:
                        writer.writerow(['Market Outlook', market_data['market_outlook']])
                    
                    writer.writerow([])  # Empty row
                    
                    if 'key_risks' in market_data:
                        writer.writerow(['Key Risks'])
                        for risk in market_data['key_risks']:
                            writer.writerow([risk])
                        writer.writerow([])
                    
                    if 'opportunities' in market_data:
                        writer.writerow(['Opportunities'])
                        for opp in market_data['opportunities']:
                            writer.writerow([opp])
                
                files_created.append(market_file)
                total_size += market_file.stat().st_size
            
            # Performance analysis
            if 'performance_analysis' in ai_data:
                perf_file = csv_dir / 'performance_analysis.csv'
                perf_data = ai_data['performance_analysis']
                
                with open(perf_file, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(['Performance Analysis'])
                    writer.writerow(['Metric', 'Value'])
                    for key, value in perf_data.items():
                        writer.writerow([key.replace('_', ' ').title(), value])
                
                files_created.append(perf_file)
                total_size += perf_file.stat().st_size
        
        # Export Swiss allocation data if available
        if 'swiss_allocation' in data:
            swiss_file = csv_dir / 'swiss_allocation.csv'
            swiss_data = data['swiss_allocation']
            
            with open(swiss_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                
                # Target allocation
                writer.writerow(['Swiss Investment Strategy - Target Allocation'])
                writer.writerow(['Metric', 'Value'])
                target = swiss_data.get('target_allocation', {})
                writer.writerow(['Swiss ETF Target %', target.get('swiss_etf_percentage', 67)])
                writer.writerow(['Swiss Stocks Target %', target.get('swiss_stocks_percentage', 33)])
                writer.writerow(['Monthly Investment CHF', target.get('monthly_investment_chf', 300)])
                writer.writerow([])
                
                # Current allocation
                writer.writerow(['Current Allocation'])
                writer.writerow(['Category', 'Current %', 'Target %', 'Drift'])
                current = swiss_data.get('current_allocation', {})
                drift = swiss_data.get('allocation_drift', {})
                
                writer.writerow(['Swiss ETF', 
                               current.get('etf_percentage', 0), 
                               67, 
                               drift.get('etf_drift_percentage', drift.get('etf_drift', 0))])
                writer.writerow(['Swiss Stocks', 
                               current.get('stock_percentage', current.get('stocks_percentage', 0)), 
                               33, 
                               drift.get('stock_drift_percentage', drift.get('stocks_drift', 0))])
                writer.writerow([])
                
                # Securities Universe
                writer.writerow(['Swiss Securities Universe'])
                writer.writerow(['Category', 'Symbols'])
                universe = swiss_data.get('swiss_securities_universe', {})
                writer.writerow(['ETF', ', '.join(universe.get('etf', []))])
                writer.writerow(['Stocks', ', '.join(universe.get('stocks', []))])
                writer.writerow([])
                
                # Investment Plan
                if 'next_investment_plan' in swiss_data:
                    plan = swiss_data['next_investment_plan']
                    writer.writerow(['Next Investment Plan (CHF 300)'])
                    writer.writerow(['Security', 'Recommended Amount CHF', 'Priority'])
                    for rec in plan.get('recommendations', []):
                        writer.writerow([rec.get('symbol', ''), 
                                       rec.get('amount', 0), 
                                       rec.get('priority', '')])
            
            files_created.append(swiss_file)
            total_size += swiss_file.stat().st_size
        
        # Export Swiss market context if available
        if 'swiss_market_context' in data:
            market_file = csv_dir / 'swiss_market_context.csv'
            market_data = data['swiss_market_context']
            
            with open(market_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Swiss Market Context'])
                writer.writerow(['Property', 'Value'])
                for key, value in market_data.items():
                    if isinstance(value, (str, int, float, bool)):
                        writer.writerow([key.replace('_', ' ').title(), value])
                    elif isinstance(value, list):
                        writer.writerow([key.replace('_', ' ').title(), ', '.join(map(str, value))])
            
            files_created.append(market_file)
            total_size += market_file.stat().st_size
        
        # Create metadata file
        metadata_file = csv_dir / 'export_metadata.csv'
        with open(metadata_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Property', 'Value'])
            writer.writerow(['Export Timestamp', datetime.now().isoformat()])
            writer.writerow(['Format', 'CSV'])
            writer.writerow(['Files Created', len(files_created)])
            writer.writerow(['Total Files Size (bytes)', total_size])
            writer.writerow(['Exported By', 'IBKR Portfolio Dashboard'])
        
        files_created.append(metadata_file)
        total_size += metadata_file.stat().st_size
        
        # Compress if requested
        final_path = csv_dir
        compressed_size = total_size
        
        if compress:
            zip_filepath = csv_dir.with_suffix('.zip')
            with zipfile.ZipFile(zip_filepath, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file_path in files_created:
                    zipf.write(file_path, file_path.relative_to(csv_dir))
            
            # Remove original directory and use compressed
            import shutil
            shutil.rmtree(csv_dir)
            final_path = zip_filepath
            compressed_size = zip_filepath.stat().st_size
        
        return {
            'success': True,
            'filename': final_path.name,
            'filepath': str(final_path),
            'format': 'csv',
            'files_created': len(files_created),
            'file_size_bytes': total_size,
            'compressed_size_bytes': compressed_size,
            'compression_ratio': f"{(1 - compressed_size/total_size)*100:.1f}%" if compress and total_size > 0 else "0%",
            'timestamp': datetime.now().isoformat()
        }

    def _export_excel(self, data: Dict[str, Any], base_filename: str, compress: bool) -> Dict[str, Any]:
        """Export data as Excel workbook"""
        filename = f"{base_filename}.xlsx"
        filepath = self.export_dir / 'excel' / filename
        
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            
            # Export account summary
            if 'account' in data:
                account_df = pd.DataFrame(list(data['account'].items()), 
                                        columns=['Metric', 'Value'])
                account_df.to_excel(writer, sheet_name='Account Summary', index=False)
            
            # Export positions
            if 'positions' in data and data['positions']:
                positions_df = pd.DataFrame(data['positions'])
                positions_df.to_excel(writer, sheet_name='Positions', index=False)
            
            # Export AI analysis
            if 'ai_advisor' in data:
                ai_data = []
                
                # Portfolio health
                if 'portfolio_health' in data['ai_advisor']:
                    for key, value in data['ai_advisor']['portfolio_health'].items():
                        ai_data.append({
                            'Category': 'Portfolio Health',
                            'Metric': key.replace('_', ' ').title(),
                            'Value': value,
                            'Description': ''
                        })
                
                # Basic recommendations
                if 'recommendations' in data['ai_advisor']:
                    for i, rec in enumerate(data['ai_advisor']['recommendations'], 1):
                        ai_data.append({
                            'Category': 'Recommendation',
                            'Metric': f'Recommendation {i}',
                            'Value': rec,
                            'Description': 'AI-generated investment advice'
                        })
                
                if ai_data:
                    ai_df = pd.DataFrame(ai_data)
                    ai_df.to_excel(writer, sheet_name='AI Analysis', index=False)
                
                # Detailed investment recommendations
                if 'detailed_investment_recommendations' in data['ai_advisor']:
                    detailed_recs = data['ai_advisor']['detailed_investment_recommendations']
                    if detailed_recs:
                        recs_df = pd.DataFrame(detailed_recs)
                        recs_df.to_excel(writer, sheet_name='Investment Recommendations', index=False)
                
                # AI Investment Recommendations (separate sheet)
                if 'investment_recommendations' in data['ai_advisor']:
                    inv_recs = data['ai_advisor']['investment_recommendations']
                    if inv_recs:
                        inv_recs_df = pd.DataFrame(inv_recs)
                        inv_recs_df.to_excel(writer, sheet_name='AI Investment Advice', index=False)
                
                # Market analysis
                if 'market_analysis' in data['ai_advisor']:
                    market_data = data['ai_advisor']['market_analysis']
                    market_rows = []
                    
                    if 'current_market_sentiment' in market_data:
                        market_rows.append({
                            'Category': 'Market Sentiment',
                            'Value': market_data['current_market_sentiment']
                        })
                    
                    if 'market_outlook' in market_data:
                        market_rows.append({
                            'Category': 'Market Outlook',
                            'Value': market_data['market_outlook']
                        })
                    
                    if 'key_risks' in market_data:
                        for risk in market_data['key_risks']:
                            market_rows.append({
                                'Category': 'Key Risk',
                                'Value': risk
                            })
                    
                    if 'opportunities' in market_data:
                        for opp in market_data['opportunities']:
                            market_rows.append({
                                'Category': 'Opportunity',
                                'Value': opp
                            })
                    
                    if market_rows:
                        market_df = pd.DataFrame(market_rows)
                        market_df.to_excel(writer, sheet_name='Market Analysis', index=False)
                
                # Performance analysis
                if 'performance_analysis' in data['ai_advisor']:
                    perf_data = data['ai_advisor']['performance_analysis']
                    perf_df = pd.DataFrame(list(perf_data.items()), 
                                         columns=['Metric', 'Value'])
                    perf_df.to_excel(writer, sheet_name='Performance Analysis', index=False)
            
            # Export Swiss allocation data if available
            if 'swiss_allocation' in data:
                swiss_data = data['swiss_allocation']
                
                # Target allocation sheet
                target_data = []
                target = swiss_data.get('target_allocation', {})
                target_data.append(['Swiss ETF Target %', target.get('swiss_etf_percentage', 67)])
                target_data.append(['Swiss Stocks Target %', target.get('swiss_stocks_percentage', 33)])
                target_data.append(['Monthly Investment CHF', target.get('monthly_investment_chf', 300)])
                
                target_df = pd.DataFrame(target_data, columns=['Metric', 'Value'])
                target_df.to_excel(writer, sheet_name='Swiss Targets', index=False)
                
                # Current allocation comparison
                allocation_data = []
                current = swiss_data.get('current_allocation', {})
                drift = swiss_data.get('allocation_drift', {})
                
                allocation_data.append(['Swiss ETF', current.get('etf_percentage', 0), 67, drift.get('etf_drift_percentage', drift.get('etf_drift', 0))])
                allocation_data.append(['Swiss Stocks', current.get('stock_percentage', current.get('stocks_percentage', 0)), 33, drift.get('stock_drift_percentage', drift.get('stocks_drift', 0))])
                
                allocation_df = pd.DataFrame(allocation_data, 
                                           columns=['Category', 'Current %', 'Target %', 'Drift'])
                allocation_df.to_excel(writer, sheet_name='Swiss Allocation', index=False)
                
                # Securities Universe
                universe_data = []
                universe = swiss_data.get('swiss_securities_universe', {})
                for etf in universe.get('etf', []):
                    universe_data.append(['ETF', etf])
                for stock in universe.get('stocks', []):
                    universe_data.append(['Stock', stock])
                
                if universe_data:
                    universe_df = pd.DataFrame(universe_data, columns=['Type', 'Symbol'])
                    universe_df.to_excel(writer, sheet_name='Swiss Securities', index=False)
                
                # Investment Plan
                if 'next_investment_plan' in swiss_data:
                    plan = swiss_data['next_investment_plan']
                    plan_data = []
                    for rec in plan.get('recommendations', []):
                        plan_data.append([
                            rec.get('symbol', ''),
                            rec.get('amount', 0),
                            rec.get('priority', '')
                        ])
                    
                    if plan_data:
                        plan_df = pd.DataFrame(plan_data, 
                                             columns=['Symbol', 'Amount CHF', 'Priority'])
                        plan_df.to_excel(writer, sheet_name='Investment Plan', index=False)
            
            # Export Swiss market context if available
            if 'swiss_market_context' in data:
                market_context = data['swiss_market_context']
                context_data = []
                
                for key, value in market_context.items():
                    if isinstance(value, (str, int, float, bool)):
                        context_data.append([key.replace('_', ' ').title(), value])
                    elif isinstance(value, list) and len(value) <= 20:  # Limit list size for Excel
                        context_data.append([key.replace('_', ' ').title(), ', '.join(map(str, value))])
                
                if context_data:
                    context_df = pd.DataFrame(context_data, columns=['Property', 'Value'])
                    context_df.to_excel(writer, sheet_name='Swiss Market', index=False)
            
            # Export metadata
            metadata_data = [
                ['Export Timestamp', datetime.now().isoformat()],
                ['Format', 'Excel'],
                ['Exported By', 'IBKR Portfolio Dashboard'],
                ['Version', '1.0']
            ]
            metadata_df = pd.DataFrame(metadata_data, columns=['Property', 'Value'])
            metadata_df.to_excel(writer, sheet_name='Metadata', index=False)
        
        file_size = filepath.stat().st_size
        
        # Compress if requested
        if compress:
            zip_filepath = filepath.with_suffix('.xlsx.zip')
            with zipfile.ZipFile(zip_filepath, 'w', zipfile.ZIP_DEFLATED) as zipf:
                zipf.write(filepath, filename)
            
            # Remove original file and use compressed
            filepath.unlink()
            filepath = zip_filepath
            filename = zip_filepath.name
            compressed_size = zip_filepath.stat().st_size
        else:
            compressed_size = file_size
        
        return {
            'success': True,
            'filename': filename,
            'filepath': str(filepath),
            'format': 'excel',
            'file_size_bytes': file_size,
            'compressed_size_bytes': compressed_size,
            'compression_ratio': f"{(1 - compressed_size/file_size)*100:.1f}%" if (compress and file_size > 0) else "0%",
            'timestamp': datetime.now().isoformat()
        }

    def _cleanup_old_exports(self):
        """Remove old export files based on retention policy"""
        try:
            retention_days = self.config.get('retention_days', 90)
            cutoff_date = datetime.now() - timedelta(days=retention_days)
            
            deleted_files = 0
            for format_dir in ['json', 'csv', 'excel']:
                format_path = self.export_dir / format_dir
                if not format_path.exists():
                    continue
                
                for file_path in format_path.rglob('*'):
                    if file_path.is_file():
                        file_time = datetime.fromtimestamp(file_path.stat().st_mtime)
                        if file_time < cutoff_date:
                            file_path.unlink()
                            deleted_files += 1
                    elif file_path.is_dir() and file_path != format_path:
                        # Check if directory is empty and old
                        if not any(file_path.iterdir()):
                            dir_time = datetime.fromtimestamp(file_path.stat().st_mtime)
                            if dir_time < cutoff_date:
                                file_path.rmdir()
                                deleted_files += 1
            
            if deleted_files > 0:
                logger.info(f"Cleaned up {deleted_files} old export files")
                
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")

    def list_exports(self) -> Dict[str, List[Dict[str, Any]]]:
        """List all available export files"""
        exports = {'json': [], 'csv': [], 'excel': []}
        
        try:
            for format_type in ['json', 'csv', 'excel']:
                format_path = self.export_dir / format_type
                if not format_path.exists():
                    continue
                
                for file_path in format_path.iterdir():
                    if file_path.is_file():
                        stat = file_path.stat()
                        exports[format_type].append({
                            'filename': file_path.name,
                            'filepath': str(file_path),
                            'size_bytes': stat.st_size,
                            'size_human': self._format_file_size(stat.st_size),
                            'created': datetime.fromtimestamp(stat.st_ctime).isoformat(),
                            'modified': datetime.fromtimestamp(stat.st_mtime).isoformat()
                        })
                    elif file_path.is_dir():
                        # CSV directories
                        stat = file_path.stat()
                        total_size = sum(f.stat().st_size for f in file_path.rglob('*') if f.is_file())
                        exports[format_type].append({
                            'filename': file_path.name,
                            'filepath': str(file_path),
                            'size_bytes': total_size,
                            'size_human': self._format_file_size(total_size),
                            'created': datetime.fromtimestamp(stat.st_ctime).isoformat(),
                            'modified': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                            'type': 'directory'
                        })
        
        except Exception as e:
            logger.error(f"Error listing exports: {e}")
        
        return exports

    def _format_file_size(self, size_bytes: int) -> str:
        """Format file size in human readable format"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"

    def start_automated_exports(self):
        """Start automated export scheduler"""
        if self.scheduler_running:
            logger.warning("Automated exports already running")
            return
        
        if not self.config.get('auto_export', False):
            logger.info("Automated exports disabled in configuration")
            return
        
        frequency = self.config.get('export_frequency', 'daily')
        export_format = self.config.get('export_format', 'json')
        
        # Schedule exports based on frequency on instance-scoped scheduler
        if frequency == 'hourly':
            self.scheduler.every().hour.do(self._automated_export_job, export_format)
        elif frequency == 'weekly':
            self.scheduler.every().week.do(self._automated_export_job, export_format)
        else:  # daily
            self.scheduler.every().day.at("02:00").do(self._automated_export_job, export_format)
        
        # Start scheduler in separate thread
        self.scheduler_running = True
        self.scheduler_thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self.scheduler_thread.start()
        
        logger.info(f"Automated exports started - {frequency} exports in {export_format} format")

    def stop_automated_exports(self):
        """Stop automated export scheduler"""
        self.scheduler_running = False
        self.scheduler.clear()
        logger.info("Automated exports stopped")

    def _run_scheduler(self):
        """Run the scheduler in background thread"""
        while self.scheduler_running:
            self.scheduler.run_pending()
            time.sleep(60)  # Check every minute

    def _automated_export_job(self, export_format: str):
        """Job function for automated exports"""
        try:
            logger.info(f"Automated export job triggered - format: {export_format}")
            
            # Import here to avoid circular import
            from ..routes import get_current_portfolio_data
            
            # Get current portfolio data
            portfolio_data = get_current_portfolio_data()
            if not portfolio_data:
                logger.warning("Automated export skipped: IBKR not connected")
                return
            
            # Perform export
            result = self.export_portfolio_data(portfolio_data, export_format)
            
            if result.get('success'):
                logger.info(f"Automated export completed: {result['filename']}")
            else:
                logger.error(f"Automated export failed: {result.get('error', 'Unknown error')}")
                
        except Exception as e:
            logger.error(f"Automated export job failed: {e}")

    def _enrich_with_swiss_data(self, portfolio_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enrich portfolio data with Swiss investment strategy context
        """
        try:
            enriched_data = copy.deepcopy(portfolio_data)
            
            # Add Swiss allocation analysis
            positions = portfolio_data.get('positions', [])
            
            # Convert positions to DataFrame format for Swiss strategy
            import pandas as pd
            if positions:
                positions_df = pd.DataFrame(positions)
            else:
                positions_df = pd.DataFrame()
            
            # Calculate current allocation and drift
            current_allocation = self.swiss_strategy.calculate_current_allocation(positions_df)
            allocation_drift = self.swiss_strategy.calculate_allocation_drift(current_allocation)
            investment_plan = self.swiss_strategy.generate_monthly_investment_plan(current_allocation)
            
            # Format Swiss data for export
            enriched_data['swiss_allocation'] = {
                'target_allocation': {
                    'swiss_etf_percentage': 67,
                    'swiss_stocks_percentage': 33,
                    'monthly_investment_chf': 300
                },
                'current_allocation': current_allocation,
                'allocation_drift': allocation_drift,
                'next_investment_plan': investment_plan,
                'swiss_securities_universe': {
                    'etf': ['CHSPI'],
                    'stocks': ['NESN', 'ROG', 'NOVN', 'UBSG', 'ABBN', 'LONN']
                },
                'analysis_timestamp': datetime.now().isoformat(),
                'currency': 'CHF'
            }
            
            # Add Swiss market context
            try:
                market_status = self.swiss_market.get_market_status()
                etf_symbols = self.swiss_market.get_swiss_etf_symbols()
                stock_symbols = self.swiss_market.get_swiss_stock_symbols()
                
                enriched_data['swiss_market_context'] = {
                    'market_status': market_status,
                    'total_etf_symbols': len(etf_symbols),
                    'total_stock_symbols': len(stock_symbols),
                    'tracked_symbols': etf_symbols + stock_symbols[:5],  # First 5 stocks
                    'data_source': 'SIX Swiss Exchange',
                    'last_updated': datetime.now().isoformat()
                }
            except Exception as e:
                logger.warning(f"Could not add Swiss market context: {e}")
                enriched_data['swiss_market_context'] = {
                    'status': 'unavailable',
                    'error': str(e)
                }
            
            # Format CHF amounts in account data (iterate over snapshot list to avoid RuntimeError)
            if 'account' in enriched_data and isinstance(enriched_data['account'], dict):
                account = enriched_data['account']
                for key, value in list(account.items()):
                    if isinstance(value, (int, float)) and 'value' in key.lower():
                        account[f"{key}_chf"] = f"CHF {value:,.2f}"
            
            # Enhance positions with Swiss context
            if 'positions' in enriched_data:
                enhanced_positions = []
                
                # Get Swiss symbols list for checking
                swiss_etf_symbols = self.swiss_market.get_swiss_etf_symbols()
                swiss_stock_symbols = self.swiss_market.get_swiss_stock_symbols()
                all_swiss_symbols = swiss_etf_symbols + swiss_stock_symbols
                
                for pos in enriched_data['positions']:
                    enhanced_pos = pos.copy()
                    
                    # Check if position is Swiss security
                    symbol = pos.get('Symbol', '')
                    if symbol in all_swiss_symbols:
                        enhanced_pos['is_swiss_security'] = True
                        enhanced_pos['swiss_company_name'] = get_security_info(symbol, pos.get('Currency', 'CHF')).get('name', symbol)
                        enhanced_pos['target_allocation_category'] = (
                            'Swiss ETF' if symbol in swiss_etf_symbols else 'Swiss Stock'
                        )
                    else:
                        enhanced_pos['is_swiss_security'] = False
                        enhanced_pos['target_allocation_category'] = 'Non-target'
                    
                    # Format CHF values
                    for value_key in ['Market Value', 'Average Cost', 'Unrealized PnL']:
                        if value_key in enhanced_pos and isinstance(enhanced_pos[value_key], (int, float)):
                            enhanced_pos[f"{value_key}_CHF"] = f"CHF {enhanced_pos[value_key]:,.2f}"
                    
                    enhanced_positions.append(enhanced_pos)
                
                enriched_data['positions'] = enhanced_positions
            
            logger.info("Successfully enriched portfolio data with Swiss investment context")
            return enriched_data
            
        except Exception as e:
            logger.error(f"Error enriching data with Swiss context: {e}")
            # Return original data if enrichment fails
            return portfolio_data


# Global export manager instance
export_manager = PortfolioExportManager()

def get_export_manager() -> PortfolioExportManager:
    """Get the global export manager instance"""
    return export_manager


if __name__ == "__main__":
    # Test the export manager with enhanced AI recommendations
    test_data = {
        'account': {
            'account_id': 'TEST123',
            'total_value': 150000.00,
            'cash_balance': 5000.00,
            'unrealized_pnl': 2500.00
        },
        'positions': [
            {
                'Symbol': 'AAPL',
                'Position': 100,
                'Market Price': 180.50,
                'Market Value': 18050.00,
                'Average Cost': 175.00,
                'Unrealized PnL': 550.00
            },
            {
                'Symbol': 'GOOGL',
                'Position': 50,
                'Market Price': 2800.00,
                'Market Value': 140000.00,
                'Average Cost': 2750.00,
                'Unrealized PnL': 2500.00
            }
        ],
        'ai_advisor': {
            'portfolio_health': {
                'overall_score': 85,
                'risk_score': 42,
                'diversification_score': 78,
                'performance_score': 88,
                'volatility_score': 65
            },
            'recommendations': [
                'Portfolio shows good diversification',
                'Consider taking profits on GOOGL',
                'Monitor market volatility'
            ],
            'detailed_investment_recommendations': [
                {
                    'id': 'REBAL_001',
                    'title': 'Portfolio Rebalancing Opportunity',
                    'category': 'Portfolio Management',
                    'recommendation_type': 'Rebalance',
                    'description': 'Consider rebalancing your portfolio for better risk management',
                    'action': 'Sell some GOOGL shares',
                    'rationale': 'Position is over-weighted',
                    'risk_level': 'Low',
                    'potential_return': '5-8%',
                    'time_horizon': 'Short-term',
                    'confidence': 0.85,
                    'priority': 'High',
                    'impact': 'Risk Reduction',
                    'estimated_cost': 0.00,
                    'tax_implications': 'Capital gains tax',
                    'market_conditions': 'Favorable',
                    'created_date': '2025-09-14T18:00:00Z'
                }
            ],
            'investment_recommendations': [
                {
                    'title': '🚀 Growth Opportunity',
                    'description': 'Consider adding exposure to technology ETFs for long-term growth potential.',
                    'risk_level': 'Medium',
                    'impact': 'Portfolio Growth',
                    'action': 'Buy QQQ or VGT',
                    'priority': 'High',
                    'timeline': '1-3 months'
                },
                {
                    'title': '⚖️ Risk Management',
                    'description': 'Your portfolio shows concentration in large-cap growth. Consider adding defensive positions.',
                    'risk_level': 'Low',
                    'impact': 'Risk Reduction',
                    'action': 'Add VUG or dividend ETFs',
                    'priority': 'Medium',
                    'timeline': 'Immediate'
                },
                {
                    'title': '💰 Profit Taking',
                    'description': 'GOOGL has shown strong performance. Consider taking partial profits.',
                    'risk_level': 'Low',
                    'impact': 'Profit Realization',
                    'action': 'Sell 10-15% of GOOGL position',
                    'priority': 'Medium',
                    'timeline': '2-4 weeks'
                }
            ],
            'market_analysis': {
                'current_market_sentiment': 'Cautiously Optimistic',
                'key_risks': ['Interest rate uncertainty', 'Tech sector concentration'],
                'opportunities': ['Value stocks', 'International diversification'],
                'market_outlook': 'Mixed signals in current market'
            },
            'performance_analysis': {
                'ytd_return': '+12.3%',
                'vs_sp500': '+2.1% outperformance',
                'volatility_vs_benchmark': '+15% higher',
                'sharpe_ratio': 1.24,
                'max_drawdown': '-8.2%',
                'win_rate': '68%'
            },
            'next_review_date': '2025-09-21T18:00:00Z',
            'analysis_timestamp': '2025-09-14T18:00:00Z'
        }
    }
    
    manager = PortfolioExportManager()
    
    # Test JSON export
    result = manager.export_portfolio_data(test_data, 'json')
    print("JSON Export Result:", json.dumps(result, indent=2))
    
    # Test CSV export
    result = manager.export_portfolio_data(test_data, 'csv')
    print("CSV Export Result:", json.dumps(result, indent=2))
    
    # Test Excel export
    result = manager.export_portfolio_data(test_data, 'excel')
    print("Excel Export Result:", json.dumps(result, indent=2))
    
    # List exports
    exports = manager.list_exports()
    print("Available Exports:", json.dumps(exports, indent=2))