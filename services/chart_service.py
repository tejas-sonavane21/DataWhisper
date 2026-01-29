"""
Chart Service - Handles all visualization generation
Enhanced with AI-driven smart chart creation
"""
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from typing import Dict, Any, List, Optional
import json


class ChartService:
    """Service for generating interactive charts and visualizations"""
    
    # Modern color palette
    COLORS = [
        '#6366f1',  # Indigo
        '#8b5cf6',  # Purple
        '#ec4899',  # Pink
        '#f43f5e',  # Rose
        '#f97316',  # Orange
        '#eab308',  # Yellow
        '#22c55e',  # Green
        '#14b8a6',  # Teal
        '#06b6d4',  # Cyan
        '#3b82f6',  # Blue
    ]
    
    # Dark theme template
    TEMPLATE = 'plotly_dark'
    
    def __init__(self, df: pd.DataFrame = None):
        self.df = df
    
    def set_dataframe(self, df: pd.DataFrame):
        """Set the DataFrame to use for charts"""
        self.df = df
    
    def _get_common_layout(self, title: str = "") -> Dict[str, Any]:
        """Get common layout settings for charts"""
        return {
            'template': self.TEMPLATE,
            'paper_bgcolor': 'rgba(0,0,0,0)',
            'plot_bgcolor': 'rgba(0,0,0,0)',
            'font': {'family': 'Inter, sans-serif', 'color': '#e2e8f0'},
            'title': {
                'text': title,
                'font': {'size': 16, 'color': '#f1f5f9'}
            },
            'margin': {'l': 40, 'r': 40, 't': 60, 'b': 40},
            'hoverlabel': {
                'bgcolor': '#1e293b',
                'font_size': 12,
                'font_family': 'Inter, sans-serif'
            }
        }
    
    def generate_smart_charts(self, ai_recommendations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Generate charts based on AI recommendations
        
        Args:
            ai_recommendations: List of chart configs from Gemini
        
        Returns:
            List of rendered chart objects
        """
        if self.df is None or self.df.empty:
            return []
        
        charts = []
        
        for i, config in enumerate(ai_recommendations[:6]):  # Limit to 6 charts
            try:
                chart = self.create_smart_chart(config)
                if chart:
                    chart['priority'] = config.get('priority', i + 1)
                    charts.append(chart)
            except Exception as e:
                print(f"Error creating chart: {e}")
                continue
        
        # Sort by priority
        charts.sort(key=lambda x: x.get('priority', 999))
        
        return charts
    
    def create_smart_chart(self, config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Create a chart based on AI configuration with aggregation support
        """
        chart_type = config.get('type', 'bar').lower()
        x_col = config.get('x_column')
        y_col = config.get('y_column')
        title = config.get('title', 'Chart')
        aggregation = config.get('aggregation', 'none')
        top_n = config.get('top_n', 10)
        color_col = config.get('color_column')
        
        # Validate columns exist
        if x_col and x_col not in self.df.columns:
            return None
        if y_col and y_col not in self.df.columns:
            return None
        
        try:
            if chart_type == 'bar':
                return self._create_smart_bar(x_col, y_col, title, aggregation, top_n)
            elif chart_type == 'pie':
                return self._create_smart_pie(x_col, y_col, title, aggregation, top_n)
            elif chart_type == 'line':
                return self._create_smart_line(x_col, y_col, title, aggregation)
            elif chart_type == 'scatter':
                return self._create_smart_scatter(x_col, y_col, title, color_col)
            elif chart_type == 'histogram':
                return self.create_histogram(x_col)
            elif chart_type == 'box':
                cols = [x_col] if x_col else self.df.select_dtypes(include=[np.number]).columns[:5].tolist()
                return self.create_box_plot(cols)
            elif chart_type == 'heatmap':
                return self.create_correlation_heatmap()
            else:
                return None
        except Exception as e:
            print(f"Chart creation error: {e}")
            return None
    
    def _create_smart_bar(self, x_col: str, y_col: str = None, title: str = "Bar Chart", 
                          aggregation: str = "count", top_n: int = 10) -> Dict[str, Any]:
        """Create bar chart with smart aggregation"""
        if y_col and aggregation != 'count':
            # Aggregate y by x
            if aggregation == 'sum':
                data = self.df.groupby(x_col)[y_col].sum()
            elif aggregation == 'mean':
                data = self.df.groupby(x_col)[y_col].mean()
            else:
                data = self.df.groupby(x_col)[y_col].sum()
            
            data = data.sort_values(ascending=False).head(top_n)
            y_label = f"{aggregation.title()} of {y_col}"
        else:
            # Count occurrences
            data = self.df[x_col].value_counts().head(top_n)
            y_label = "Count"
        
        fig = go.Figure(data=[go.Bar(
            x=data.index.astype(str).tolist(),
            y=data.values.tolist(),
            marker={'color': self.COLORS[:len(data)], 'opacity': 0.85},
            hovertemplate='%{x}: %{y:,.0f}<extra></extra>'
        )])
        
        fig.update_layout(**self._get_common_layout(title))
        fig.update_layout(xaxis_title=x_col, yaxis_title=y_label)
        
        return {
            "id": f"smart_bar_{x_col}_{y_col or 'count'}",
            "title": title,
            "type": "bar",
            "chart_json": fig.to_json()
        }
    
    def _create_smart_pie(self, x_col: str, y_col: str = None, title: str = "Pie Chart",
                          aggregation: str = "count", top_n: int = 8) -> Dict[str, Any]:
        """Create pie chart with smart aggregation"""
        if y_col and aggregation != 'count':
            if aggregation == 'sum':
                data = self.df.groupby(x_col)[y_col].sum()
            elif aggregation == 'mean':
                data = self.df.groupby(x_col)[y_col].mean()
            else:
                data = self.df.groupby(x_col)[y_col].sum()
        else:
            data = self.df[x_col].value_counts()
        
        data = data.head(top_n)
        
        # Add "Other" category if there are more items
        if len(self.df[x_col].unique()) > top_n:
            if y_col and aggregation != 'count':
                other_val = self.df.groupby(x_col)[y_col].sum().iloc[top_n:].sum() if aggregation == 'sum' else 0
            else:
                other_val = self.df[x_col].value_counts().iloc[top_n:].sum()
            if other_val > 0:
                data['Other'] = other_val
        
        fig = go.Figure(data=[go.Pie(
            labels=data.index.astype(str).tolist(),
            values=data.values.tolist(),
            hole=0.35,
            marker={'colors': self.COLORS[:len(data)]},
            textinfo='label+percent',
            textfont={'size': 11},
            hovertemplate='%{label}: %{value:,.0f} (%{percent})<extra></extra>'
        )])
        
        fig.update_layout(**self._get_common_layout(title))
        
        return {
            "id": f"smart_pie_{x_col}",
            "title": title,
            "type": "pie",
            "chart_json": fig.to_json()
        }
    
    def _create_smart_line(self, x_col: str, y_col: str, title: str = "Line Chart",
                           aggregation: str = "none") -> Dict[str, Any]:
        """Create line chart with optional aggregation"""
        if aggregation == 'sum':
            data = self.df.groupby(x_col)[y_col].sum().reset_index()
        elif aggregation == 'mean':
            data = self.df.groupby(x_col)[y_col].mean().reset_index()
        else:
            data = self.df[[x_col, y_col]].sort_values(x_col)
        
        fig = go.Figure(data=[go.Scatter(
            x=data[x_col] if isinstance(data, pd.DataFrame) else data.index,
            y=data[y_col] if isinstance(data, pd.DataFrame) else data.values,
            mode='lines+markers',
            line={'color': '#6366f1', 'width': 2},
            marker={'size': 6, 'color': '#6366f1'},
            hovertemplate=f'{x_col}: %{{x}}<br>{y_col}: %{{y:,.2f}}<extra></extra>'
        )])
        
        fig.update_layout(**self._get_common_layout(title))
        fig.update_layout(xaxis_title=x_col, yaxis_title=y_col)
        
        return {
            "id": f"smart_line_{x_col}_{y_col}",
            "title": title,
            "type": "line",
            "chart_json": fig.to_json()
        }
    
    def _create_smart_scatter(self, x_col: str, y_col: str, title: str = "Scatter Plot",
                              color_col: str = None) -> Dict[str, Any]:
        """Create scatter plot with optional color dimension"""
        if color_col and color_col in self.df.columns:
            fig = px.scatter(
                self.df, x=x_col, y=y_col, color=color_col,
                color_discrete_sequence=self.COLORS,
                template=self.TEMPLATE,
                title=title
            )
        else:
            fig = go.Figure(data=[go.Scatter(
                x=self.df[x_col],
                y=self.df[y_col],
                mode='markers',
                marker={'color': '#6366f1', 'size': 8, 'opacity': 0.7},
                hovertemplate=f'{x_col}: %{{x}}<br>{y_col}: %{{y}}<extra></extra>'
            )])
        
        fig.update_layout(**self._get_common_layout(title))
        fig.update_layout(xaxis_title=x_col, yaxis_title=y_col)
        
        return {
            "id": f"smart_scatter_{x_col}_{y_col}",
            "title": title,
            "type": "scatter",
            "chart_json": fig.to_json()
        }
    
    def generate_auto_charts(self) -> List[Dict[str, Any]]:
        """Fallback: Generate basic charts if AI recommendations aren't available"""
        if self.df is None or self.df.empty:
            return []
        
        charts = []
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = self.df.select_dtypes(include=['object', 'category']).columns.tolist()
        
        # Find meaningful columns
        # Look for sales/revenue/amount type columns
        value_cols = [c for c in numeric_cols if any(x in c.lower() for x in ['sales', 'revenue', 'amount', 'price', 'total', 'quantity', 'profit'])]
        # Look for grouping columns
        group_cols = [c for c in categorical_cols if any(x in c.lower() for x in ['region', 'category', 'type', 'department', 'country', 'city', 'segment'])]
        
        # 1. If we have value and group columns, create a meaningful bar chart
        if value_cols and group_cols:
            charts.append(self._create_smart_bar(group_cols[0], value_cols[0], 
                f"Total {value_cols[0]} by {group_cols[0]}", 'sum'))
        
        # 2. Create pie chart for first categorical column
        if categorical_cols:
            col = group_cols[0] if group_cols else categorical_cols[0]
            if value_cols:
                charts.append(self._create_smart_pie(col, value_cols[0], 
                    f"{value_cols[0]} Distribution by {col}", 'sum'))
            else:
                charts.append(self._create_smart_pie(col, None, 
                    f"Distribution of {col}", 'count'))
        
        # 3. Distribution histogram for key numeric column
        if value_cols:
            charts.append(self.create_histogram(value_cols[0]))
        elif numeric_cols:
            charts.append(self.create_histogram(numeric_cols[0]))
        
        # 4. Correlation heatmap if multiple numeric columns
        if len(numeric_cols) >= 2:
            charts.append(self.create_correlation_heatmap())
        
        # 5. Box plot for value distributions
        if value_cols:
            charts.append(self.create_box_plot(value_cols[:5]))
        elif len(numeric_cols) > 0:
            charts.append(self.create_box_plot(numeric_cols[:5]))
        
        return charts
    
    def create_histogram(self, column: str, bins: int = 30) -> Dict[str, Any]:
        """Create histogram for a numeric column"""
        fig = go.Figure(data=[go.Histogram(
            x=self.df[column].dropna(),
            nbinsx=bins,
            marker={'color': '#6366f1', 'opacity': 0.8},
            hovertemplate='Range: %{x}<br>Count: %{y}<extra></extra>'
        )])
        
        fig.update_layout(**self._get_common_layout(f"Distribution of {column}"))
        fig.update_layout(xaxis_title=column, yaxis_title="Frequency")
        
        return {
            "id": f"histogram_{column}",
            "title": f"Distribution of {column}",
            "type": "histogram",
            "chart_json": fig.to_json()
        }
    
    def create_correlation_heatmap(self) -> Dict[str, Any]:
        """Create correlation heatmap for numeric columns"""
        numeric_df = self.df.select_dtypes(include=[np.number])
        
        if len(numeric_df.columns) > 10:
            numeric_df = numeric_df[numeric_df.columns[:10]]
        
        corr_matrix = numeric_df.corr()
        
        fig = go.Figure(data=go.Heatmap(
            z=corr_matrix.values,
            x=corr_matrix.columns.tolist(),
            y=corr_matrix.index.tolist(),
            colorscale='RdBu_r',
            zmid=0,
            text=np.round(corr_matrix.values, 2),
            texttemplate='%{text}',
            textfont={'size': 10},
            hovertemplate='%{x} vs %{y}<br>Correlation: %{z:.2f}<extra></extra>'
        ))
        
        fig.update_layout(**self._get_common_layout("Correlation Matrix"))
        
        return {
            "id": "correlation_heatmap",
            "title": "Correlation Matrix",
            "type": "heatmap",
            "chart_json": fig.to_json()
        }
    
    def create_box_plot(self, columns: List[str]) -> Dict[str, Any]:
        """Create box plot for multiple numeric columns"""
        fig = go.Figure()
        
        for i, col in enumerate(columns):
            if col in self.df.columns:
                fig.add_trace(go.Box(
                    y=self.df[col].dropna(),
                    name=col,
                    marker={'color': self.COLORS[i % len(self.COLORS)]},
                    boxmean=True
                ))
        
        fig.update_layout(**self._get_common_layout("Value Distributions"))
        fig.update_layout(yaxis_title="Values", showlegend=True)
        
        return {
            "id": "box_plot",
            "title": "Value Distributions",
            "type": "box",
            "chart_json": fig.to_json()
        }
    
    def create_custom_chart(self, config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Create chart from chat request config"""
        return self.create_smart_chart(config)
    
    def create_result_chart(self, result_data: Any, config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Create a chart from query result data"""
        title = config.get('title', 'Query Result')
        chart_type = config.get('type', 'bar')
        
        try:
            if isinstance(result_data, pd.Series):
                # Series with index and values
                if chart_type == 'pie':
                    fig = go.Figure(data=[go.Pie(
                        labels=result_data.index.astype(str).tolist(),
                        values=result_data.values.tolist(),
                        hole=0.35,
                        marker={'colors': self.COLORS}
                    )])
                else:
                    fig = go.Figure(data=[go.Bar(
                        x=result_data.index.astype(str).tolist(),
                        y=result_data.values.tolist(),
                        marker={'color': self.COLORS[:len(result_data)]}
                    )])
                
                fig.update_layout(**self._get_common_layout(title))
                return {
                    "id": f"result_chart_{hash(title) % 10000}",
                    "title": title,
                    "type": chart_type,
                    "chart_json": fig.to_json()
                }
            
            elif isinstance(result_data, pd.DataFrame) and len(result_data.columns) >= 2:
                x_col = result_data.columns[0]
                y_col = result_data.columns[1]
                
                fig = go.Figure(data=[go.Bar(
                    x=result_data[x_col].astype(str).tolist(),
                    y=result_data[y_col].tolist(),
                    marker={'color': self.COLORS[0]}
                )])
                
                fig.update_layout(**self._get_common_layout(title))
                fig.update_layout(xaxis_title=str(x_col), yaxis_title=str(y_col))
                
                return {
                    "id": f"result_chart_{hash(title) % 10000}",
                    "title": title,
                    "type": "bar",
                    "chart_json": fig.to_json()
                }
        except Exception as e:
            print(f"Error creating result chart: {e}")
        
        return None
