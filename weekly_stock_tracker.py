import yfinance as yf
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import os
import subprocess
from datetime import datetime, timedelta
import matplotlib.dates as mdates

class StockTracker:
    def __init__(self, tickers):
        """
        Initialize the StockTracker with a list of stock tickers.
        
        Args:
            tickers (list): List of stock ticker symbols to track
        """
        self.tickers = tickers
        self.output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stock_reports")
        
        # Create output directory if it doesn't exist
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            
    def get_historical_data(self, ticker, period="1y"):
        """
        Fetch historical stock data for a given ticker.
        
        Args:
            ticker (str): Stock ticker symbol
            period (str): Time period to fetch data for (default: "1y")
            
        Returns:
            pandas.DataFrame: Historical stock data
        """
        stock = yf.Ticker(ticker)
        history = stock.history(period=period)
        return history
    
    def get_trailing_eps(self, ticker):
        """
        Get trailing 4 quarters EPS for a given ticker.
        
        Args:
            ticker (str): Stock ticker symbol
            
        Returns:
            float: Trailing 4 quarters EPS, or None if not available
        """
        try:
            stock = yf.Ticker(ticker)
            
            # Get quarterly financials
            quarterly_financials = stock.quarterly_financials
            
            if quarterly_financials.empty:
                return None
            
            # Get quarterly earnings (net income)
            if 'Net Income' in quarterly_financials.index:
                quarterly_earnings = quarterly_financials.loc['Net Income']
            elif 'Net Income Common Stockholders' in quarterly_financials.index:
                quarterly_earnings = quarterly_financials.loc['Net Income Common Stockholders']
            else:
                # Try to get EPS directly from info
                info = stock.info
                return info.get('trailingEps', None)
            
            # Get the most recent 4 quarters of earnings
            recent_quarters = quarterly_earnings.head(4)
            
            # Sum up the trailing 4 quarters earnings
            trailing_earnings = recent_quarters.sum()
            
            # Get shares outstanding
            info = stock.info
            shares_outstanding = info.get('sharesOutstanding', None)
            
            if shares_outstanding is None or shares_outstanding == 0:
                # Try alternative field names
                shares_outstanding = info.get('impliedSharesOutstanding', None)
            
            if shares_outstanding is None or shares_outstanding == 0:
                # Fallback: try to get EPS directly
                return info.get('trailingEps', None)
            
            # Calculate EPS
            trailing_eps = trailing_earnings / shares_outstanding
            
            return trailing_eps
            
        except Exception as e:
            print(f"Error getting EPS for {ticker}: {e}")
            # Fallback: try to get EPS directly from info
            try:
                stock = yf.Ticker(ticker)
                info = stock.info
                return info.get('trailingEps', None)
            except:
                return None
    
    def calculate_performance_metrics(self, data):
        """
        Calculate performance metrics for a stock.
        
        Args:
            data (pandas.DataFrame): Historical stock data
            
        Returns:
            dict: Dictionary containing performance metrics
        """
        # Get current price (last closing price in the data)
        current_price = data['Close'].iloc[-1]
        
        # Get the price from the start of current week
        today = data.index[-1]
        start_of_week = today - timedelta(days=today.weekday())
        try:
            week_start_price = data.loc[data.index >= start_of_week, 'Close'].iloc[0]
        except:
            week_start_price = data['Close'].iloc[0]  # Fallback if not enough data
            
        # Get the price from the start of current quarter
        current_quarter = (today.month - 1) // 3 + 1
        quarter_start_month = (current_quarter - 1) * 3 + 1
        start_of_quarter = datetime(today.year, quarter_start_month, 1)
        
        try:
            quarter_idx = data.index.searchsorted(start_of_quarter)
            if quarter_idx >= len(data):
                quarter_idx = 0
            quarter_start_price = data['Close'].iloc[quarter_idx]
        except:
            quarter_start_price = data['Close'].iloc[0]  # Fallback if not enough data
            
        # Calculate percent changes
        week_change_pct = ((current_price - week_start_price) / week_start_price) * 100
        quarter_change_pct = ((current_price - quarter_start_price) / quarter_start_price) * 100
        
        # Calculate yearly change
        year_start_price = data['Close'].iloc[0]
        year_change_pct = ((current_price - year_start_price) / year_start_price) * 100
        
        return {
            'current_price': current_price,
            'week_start_price': week_start_price,
            'week_change_pct': week_change_pct,
            'quarter_start_price': quarter_start_price,
            'quarter_change_pct': quarter_change_pct,
            'year_start_price': year_start_price,
            'year_change_pct': year_change_pct
        }
    
    def create_price_chart(self, ticker, data, ax):
        """
        Create a price chart for a stock.
        
        Args:
            ticker (str): Stock ticker symbol
            data (pandas.DataFrame): Historical stock data
            ax (matplotlib.axes.Axes): Matplotlib axes object to plot on
        """
        ax.plot(data.index, data['Close'], linewidth=2)
        
        # Format the date axis
        ax.xaxis.set_major_locator(mdates.MonthLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
        
        # Add labels and title
        ax.set_xlabel('Date')
        ax.set_ylabel('Price')
        ax.set_title(f"{ticker} - 1 Year Price History")
        
        # Format y-axis to show currency
        ax.yaxis.set_major_formatter('${x:.2f}')
        
        # Add grid for better readability
        ax.grid(True, linestyle='--', alpha=0.7)
        
        # Rotate date labels for better readability
        plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
    
    def generate_report(self):
        """
        Generate a report for all tracked stocks.
        
        Returns:
            str: Path to the generated report file
        """
        report_date = datetime.now().strftime('%Y-%m-%d')
        pdf_filename = os.path.join(self.output_dir, f"stock_report_{report_date}.pdf")
        
        # Create PDF
        with PdfPages(pdf_filename) as pdf:
            # Summary table data
            table_data = []
            
            # For each ticker, create a page with chart and metrics
            for ticker in self.tickers:
                try:
                    print(f"Processing {ticker}...")
                    
                    # Fetch data
                    data = self.get_historical_data(ticker)
                    
                    if data.empty:
                        print(f"No data available for {ticker}, skipping...")
                        continue
                    
                    # Calculate metrics
                    metrics = self.calculate_performance_metrics(data)
                    
                    # Get trailing EPS
                    trailing_eps = self.get_trailing_eps(ticker)
                    eps_str = f"${trailing_eps:.2f}" if trailing_eps is not None else "N/A"
                    
                    # Calculate P/E ratio if EPS is available
                    pe_ratio_str = "N/A"
                    if trailing_eps is not None and trailing_eps > 0:
                        pe_ratio = metrics['current_price'] / trailing_eps
                        pe_ratio_str = f"{pe_ratio:.2f}"
                    
                    # Add to summary table
                    table_data.append([
                        ticker,
                        f"${metrics['current_price']:.2f}",
                        eps_str,
                        pe_ratio_str,
                        f"${metrics['week_start_price']:.2f}",
                        f"{metrics['week_change_pct']:.2f}%",
                        f"${metrics['quarter_start_price']:.2f}",
                        f"{metrics['quarter_change_pct']:.2f}%",
                        f"${metrics['year_start_price']:.2f}",
                        f"{metrics['year_change_pct']:.2f}%"
                    ])
                    
                    # Create figure with price chart
                    fig, ax = plt.subplots(figsize=(10, 6))
                    self.create_price_chart(ticker, data, ax)
                    plt.tight_layout()
                    
                    # Add to PDF
                    pdf.savefig(fig)
                    plt.close(fig)
                except Exception as e:
                    print(f"Error processing {ticker}: {e}")
            
            # Sort the table by ticker symbol alphabetically
            table_data.sort(key=lambda x: x[0])
            
            # Create summary table page with improved formatting
            fig, ax = plt.subplots(figsize=(14, 10))
            ax.axis('off')
            
            table_headers = [
                'Ticker', 'Current\nPrice', 'TTM\nEPS', 'P/E\nRatio', 'Week\nStart', 'Week\nChange', 
                'Quarter\nStart', 'Quarter\nChange', 'Year\nStart', 'Year\nChange'
            ]
            
            # Function to color cells based on performance
            def get_cell_colors(rows):
                colors = []
                for row in rows:
                    row_colors = ['white'] * len(row)  # Default color for all cells
                    
                    # Color the percentage change cells
                    for i in [5, 7, 9]:  # Indices of percentage columns (adjusted for new columns)
                        if i < len(row):
                            try:
                                value = float(row[i].strip('%'))
                                # Green for positive, red for negative
                                if value > 0:
                                    intensity = min(0.5, abs(value) / 100)
                                    row_colors[i] = (0.5, 0.9 - intensity, 0.5)
                                elif value < 0:
                                    intensity = min(0.5, abs(value) / 100)
                                    row_colors[i] = (0.9 - intensity, 0.5, 0.5)
                            except ValueError:
                                pass
                    
                    colors.append(row_colors)
                return colors
            
            # Get cell colors based on performance
            cell_colors = get_cell_colors(table_data)
            
            # Create the table with colored cells
            table = ax.table(
                cellText=table_data,
                colLabels=table_headers,
                loc='center',
                cellLoc='center',
                cellColours=cell_colors
            )
            
            # Style the table
            table.auto_set_font_size(False)
            table.set_fontsize(8)
            table.scale(1, 1.5)
            
            # Adjust cell widths
            table.auto_set_column_width([0, 1, 2, 3, 4, 5, 6, 7, 8, 9])
            
            # Add title
            plt.suptitle(f"Stock Performance Summary - {report_date}", fontsize=16, y=0.98)
            
            # Add to PDF
            pdf.savefig(fig, bbox_inches='tight')
            plt.close(fig)
            
            # Add a second table view with stocks sorted by performance
            fig, ax = plt.subplots(figsize=(14, 10))
            ax.axis('off')
            
            # Sort by yearly performance
            yearly_performance_data = sorted(table_data, 
                                            key=lambda x: float(x[9].strip('%')), 
                                            reverse=True)
            
            # Get cell colors for the performance-sorted table
            cell_colors_sorted = get_cell_colors(yearly_performance_data)
            
            # Create the performance-sorted table
            perf_table = ax.table(
                cellText=yearly_performance_data,
                colLabels=table_headers,
                loc='center',
                cellLoc='center',
                cellColours=cell_colors_sorted
            )
            
            # Style the table
            perf_table.auto_set_font_size(False)
            perf_table.set_fontsize(8)
            perf_table.scale(1, 1.5)
            
            # Add title
            plt.suptitle(f"Stocks Ranked by Yearly Performance - {report_date}", fontsize=16, y=0.98)
            
            # Add to PDF
            pdf.savefig(fig, bbox_inches='tight')
            plt.close(fig)
            
            # Add a third table view sorted by P/E ratio
            fig, ax = plt.subplots(figsize=(14, 10))
            ax.axis('off')
            
            # Filter out stocks without P/E ratio and sort by P/E
            pe_data = [row for row in table_data if row[3] != "N/A"]
            pe_sorted_data = sorted(pe_data, key=lambda x: float(x[3]), reverse=False)
            
            if pe_sorted_data:
                # Get cell colors for the P/E sorted table
                cell_colors_pe = get_cell_colors(pe_sorted_data)
                
                # Create the P/E sorted table
                pe_table = ax.table(
                    cellText=pe_sorted_data,
                    colLabels=table_headers,
                    loc='center',
                    cellLoc='center',
                    cellColours=cell_colors_pe
                )
                
                # Style the table
                pe_table.auto_set_font_size(False)
                pe_table.set_fontsize(8)
                pe_table.scale(1, 1.5)
                
                # Add title
                plt.suptitle(f"Stocks Ranked by P/E Ratio (Low to High) - {report_date}", fontsize=16, y=0.98)
            else:
                # If no P/E data available, show message
                ax.text(0.5, 0.5, 'No P/E ratio data available for ranking', 
                       horizontalalignment='center', verticalalignment='center',
                       transform=ax.transAxes, fontsize=16)
                plt.suptitle(f"P/E Ratio Ranking - {report_date}", fontsize=16, y=0.98)
            
            # Add to PDF
            pdf.savefig(fig, bbox_inches='tight')
            plt.close(fig)
            
        print(f"Report generated: {pdf_filename}")
        self.send_notification(pdf_filename)
        return pdf_filename

    def send_notification(self, report_path):
        """
        Send a macOS notification with the report path.
        """
        try:
            message = f"Report generated: {report_path}".replace('"', "'")
            subprocess.run(
                ["osascript", "-e", f'display notification "{message}" with title "Weekly Stock Report"'],
                check=False
            )
        except Exception as e:
            print(f"Notification failed: {e}")

# Example usage
if __name__ == "__main__":
    # List of tickers to track
    tickers = [
        'TSLA', 'MC.PA', 'FNKO', 'MALRY', 'WMT', 'RMS.PA', 'LCID', 'RIVN',
        'TSMC34.SA', 'META', 'DHR', 'SPOT', 'BRK-B', 'PLTR', 'BCUCY', 
        'BYDDY', 'SNOW', 'SHOP', 'NVDA', 'AMZN', 'DIS', 'NET', 'MSFT', 'COST', 'AAPL'
    ]

    # Global market indices
    indices = ['^GSPC', '^DJI', '^IXIC', '^FTSE', '^GDAXI', '^N225', '^HSI', '^VIX']
    
    # Create the stock tracker
    all_tickers = list(dict.fromkeys(tickers + indices))
    tracker = StockTracker(all_tickers)
    
    # Generate a report
    tracker.generate_report()
