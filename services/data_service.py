"""
Data Service - Handles all data processing operations
"""
import pandas as pd
import numpy as np
from typing import Dict, Any, Optional, Tuple, List
import io
import json
import sqlite3
import tempfile
import os


class DataService:
    """Service for data processing and analysis"""
    
    def __init__(self):
        self.df: Optional[pd.DataFrame] = None
        self.original_df: Optional[pd.DataFrame] = None
        self.filename: str = ""
        self.operation_history: List[Dict[str, Any]] = []
    
    def load_csv(self, file_content: bytes, filename: str) -> Tuple[bool, str]:
        """
        Load CSV file into DataFrame
        
        Args:
            file_content: Raw file bytes
            filename: Original filename
        
        Returns:
            Tuple of (success, message)
        """
        try:
            # Try different encodings
            for encoding in ['utf-8', 'latin-1', 'cp1252']:
                try:
                    self.df = pd.read_csv(io.BytesIO(file_content), encoding=encoding)
                    break
                except UnicodeDecodeError:
                    continue
            
            if self.df is None:
                return False, "Could not decode the CSV file. Please check the file encoding."
            
            # Store original for reset functionality
            self.original_df = self.df.copy()
            self.filename = filename
            self.operation_history = []
            
            return True, f"Successfully loaded {filename}: {self.df.shape[0]} rows, {self.df.shape[1]} columns"
        
        except pd.errors.EmptyDataError:
            return False, "The CSV file is empty."
        except pd.errors.ParserError as e:
            return False, f"Error parsing CSV: {str(e)}"
        except Exception as e:
            return False, f"Error loading file: {str(e)}"
    
    def load_excel(self, file_content: bytes, filename: str) -> Tuple[bool, str]:
        """
        Load Excel file into DataFrame
        
        Args:
            file_content: Raw file bytes
            filename: Original filename
        
        Returns:
            Tuple of (success, message)
        """
        try:
            self.df = pd.read_excel(io.BytesIO(file_content), engine='openpyxl')
            
            if self.df is None or self.df.empty:
                return False, "The Excel file is empty or could not be read."
            
            # Store original for reset functionality
            self.original_df = self.df.copy()
            self.filename = filename
            self.operation_history = []
            
            return True, f"Successfully loaded {filename}: {self.df.shape[0]} rows, {self.df.shape[1]} columns"
        
        except Exception as e:
            return False, f"Error loading Excel file: {str(e)}"
    
    def load_database(self, file_content: bytes, filename: str) -> Tuple[bool, str]:
        """
        Load SQLite database file into DataFrame
        
        Args:
            file_content: Raw file bytes
            filename: Original filename
        
        Returns:
            Tuple of (success, message)
        """
        try:
            # Write to temporary file since sqlite3 needs a file path
            with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as tmp_file:
                tmp_file.write(file_content)
                tmp_path = tmp_file.name
            
            try:
                # Connect to the database and get table names
                conn = sqlite3.connect(tmp_path)
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
                tables = cursor.fetchall()
                
                if not tables:
                    conn.close()
                    return False, "The database file contains no tables."
                
                # Get the first table (or the largest one)
                table_name = tables[0][0]
                
                # If multiple tables exist, find the one with most rows
                if len(tables) > 1:
                    max_rows = 0
                    for table in tables:
                        cursor.execute(f"SELECT COUNT(*) FROM [{table[0]}]")
                        row_count = cursor.fetchone()[0]
                        if row_count > max_rows:
                            max_rows = row_count
                            table_name = table[0]
                
                # Load the table into DataFrame
                self.df = pd.read_sql_query(f"SELECT * FROM [{table_name}]", conn)
                conn.close()
                
                if self.df is None or self.df.empty:
                    return False, f"The table '{table_name}' is empty."
                
                # Store original for reset functionality
                self.original_df = self.df.copy()
                self.filename = filename
                self.operation_history = []
                
                table_info = f" (table: {table_name})" if len(tables) > 1 else ""
                return True, f"Successfully loaded {filename}{table_info}: {self.df.shape[0]} rows, {self.df.shape[1]} columns"
            
            finally:
                # Clean up temp file
                os.unlink(tmp_path)
        
        except sqlite3.Error as e:
            return False, f"Database error: {str(e)}"
        except Exception as e:
            return False, f"Error loading database file: {str(e)}"
    
    def get_df_info(self) -> Dict[str, Any]:
        """Get comprehensive information about the current DataFrame"""
        if self.df is None:
            return {"error": "No dataset loaded"}
        
        # Get data types as strings
        dtypes = {col: str(dtype) for col, dtype in self.df.dtypes.items()}
        
        # Get null counts
        null_counts = self.df.isnull().sum().to_dict()
        
        # Get statistical summary for numeric columns
        stats = {}
        numeric_df = self.df.select_dtypes(include=[np.number])
        if not numeric_df.empty:
            stats = numeric_df.describe().to_dict()
            # Convert numpy types to Python types for JSON serialization
            for col in stats:
                stats[col] = {k: float(v) if pd.notna(v) else None for k, v in stats[col].items()}
        
        # Get sample data
        sample = self.df.head(5).to_dict(orient='records')
        # Convert any numpy/pandas types to Python types
        sample = json.loads(json.dumps(sample, default=str))
        
        # Get unique value counts for categorical columns
        categorical_info = {}
        for col in self.df.select_dtypes(include=['object', 'category']).columns:
            unique_count = self.df[col].nunique()
            if unique_count <= 20:  # Only include if reasonable number of categories
                categorical_info[col] = {
                    "unique_count": unique_count,
                    "top_values": self.df[col].value_counts().head(5).to_dict()
                }
        
        return {
            "columns": list(self.df.columns),
            "dtypes": dtypes,
            "shape": self.df.shape,
            "sample": sample,
            "stats": stats,
            "null_counts": null_counts,
            "categorical_info": categorical_info,
            "memory_usage": float(self.df.memory_usage(deep=True).sum() / 1024 / 1024),  # MB
            "filename": self.filename
        }
    
    def execute_code(self, code: str) -> Tuple[bool, str, Any]:
        """
        Execute Python code on the DataFrame
        
        Args:
            code: Python code to execute (uses 'df' as variable name)
        
        Returns:
            Tuple of (success, message, result)
        """
        if self.df is None:
            return False, "No dataset loaded", None
        
        try:
            # Create a safe execution environment with a COPY for safety
            local_vars = {
                'df': self.df.copy(), 
                'pd': pd, 
                'np': np,
                'result': None  # Initialize result variable
            }
            
            # Execute the code
            exec(code, {"__builtins__": {}}, local_vars)
            
            # FIRST: Check for a result variable (for VIEW queries)
            result = local_vars.get('result')
            if result is not None:
                return True, "Query executed successfully", result
            
            # SECOND: Check if df was modified (for EDIT operations)  
            new_df = local_vars.get('df')
            
            if new_df is not None and isinstance(new_df, pd.DataFrame):
                # Calculate changes
                rows_before = len(self.df)
                cols_before = len(self.df.columns)
                rows_after = len(new_df)
                cols_after = len(new_df.columns)
                
                # Only update if there are actual changes
                if rows_after != rows_before or cols_after != cols_before or not self.df.equals(new_df):
                    # Update the DataFrame
                    self.df = new_df
                    
                    # Log the operation
                    self.operation_history.append({
                        "code": code,
                        "rows_changed": rows_after - rows_before,
                        "cols_changed": cols_after - cols_before
                    })
                    
                    changes = []
                    if rows_after != rows_before:
                        changes.append(f"rows: {rows_before} → {rows_after}")
                    if cols_after != cols_before:
                        changes.append(f"columns: {cols_before} → {cols_after}")
                    
                    change_msg = ", ".join(changes) if changes else "Data processed"
                    return True, f"Operation successful. {change_msg}", None
            
            return True, "Code executed successfully", None
            
        except Exception as e:
            return False, f"Error executing code: {str(e)}", None
    
    def reset_to_original(self) -> Tuple[bool, str]:
        """Reset DataFrame to original state"""
        if self.original_df is None:
            return False, "No original dataset to restore"
        
        self.df = self.original_df.copy()
        self.operation_history = []
        return True, "Dataset reset to original state"
    
    def get_column_data(self, column: str) -> Dict[str, Any]:
        """Get detailed information about a specific column"""
        if self.df is None or column not in self.df.columns:
            return {"error": "Column not found"}
        
        col_data = self.df[column]
        
        result = {
            "name": column,
            "dtype": str(col_data.dtype),
            "null_count": int(col_data.isnull().sum()),
            "null_percentage": float(col_data.isnull().sum() / len(col_data) * 100),
            "unique_count": int(col_data.nunique())
        }
        
        if pd.api.types.is_numeric_dtype(col_data):
            result.update({
                "min": float(col_data.min()) if pd.notna(col_data.min()) else None,
                "max": float(col_data.max()) if pd.notna(col_data.max()) else None,
                "mean": float(col_data.mean()) if pd.notna(col_data.mean()) else None,
                "median": float(col_data.median()) if pd.notna(col_data.median()) else None,
                "std": float(col_data.std()) if pd.notna(col_data.std()) else None
            })
        else:
            result.update({
                "top_values": col_data.value_counts().head(10).to_dict()
            })
        
        return result
    
    def get_table_data(self, page: int = 1, page_size: int = 50) -> Dict[str, Any]:
        """Get paginated table data for display"""
        if self.df is None:
            return {"error": "No dataset loaded"}
        
        start = (page - 1) * page_size
        end = start + page_size
        
        page_df = self.df.iloc[start:end]
        
        return {
            "data": json.loads(page_df.to_json(orient='records', default_handler=str)),
            "columns": list(self.df.columns),
            "total_rows": len(self.df),
            "total_pages": (len(self.df) + page_size - 1) // page_size,
            "current_page": page,
            "page_size": page_size
        }
    
    def export_csv(self) -> bytes:
        """Export current DataFrame as CSV bytes"""
        if self.df is None:
            return b""
        
        return self.df.to_csv(index=False).encode('utf-8')
    
    def get_quick_stats(self) -> Dict[str, Any]:
        """Get quick overview statistics for dashboard"""
        if self.df is None:
            return {"error": "No dataset loaded"}
        
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = self.df.select_dtypes(include=['object', 'category']).columns.tolist()
        datetime_cols = self.df.select_dtypes(include=['datetime64']).columns.tolist()
        
        total_nulls = int(self.df.isnull().sum().sum())
        total_cells = int(self.df.shape[0] * self.df.shape[1])
        
        return {
            "total_rows": int(self.df.shape[0]),
            "total_columns": int(self.df.shape[1]),
            "numeric_columns": len(numeric_cols),
            "categorical_columns": len(categorical_cols),
            "datetime_columns": len(datetime_cols),
            "total_null_values": total_nulls,
            "data_completeness": round((1 - total_nulls / total_cells) * 100, 2) if total_cells > 0 else 100,
            "memory_mb": round(self.df.memory_usage(deep=True).sum() / 1024 / 1024, 2),
            "operations_performed": len(self.operation_history)
        }
