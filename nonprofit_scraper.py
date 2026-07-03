#!/usr/bin/env python3
"""
ProPublica Nonprofit Financial Data Scraper

This script scrapes financial data (revenue and expenses by year) from ProPublica's
Nonprofit Explorer website for a given organization and exports the data to CSV.

Usage:
    python nonprofit_scraper.py <EIN> [output_file.csv]
    
Example:
    python nonprofit_scraper.py 60731360 nonprofit_data.csv
"""

import requests
import csv
import sys
import json
from datetime import datetime
from typing import Dict, List, Tuple
from bs4 import BeautifulSoup
import time

class NonprofitScraper:
    """Scrapes financial data from ProPublica Nonprofit Explorer."""
    
    BASE_API_URL = "https://projects.propublica.org/nonprofits/api/v2"
    BASE_WEB_URL = "https://projects.propublica.org/nonprofits"
    
    def __init__(self, ein: str):
        """
        Initialize scraper with an organization EIN.
        
        Args:
            ein: Employer Identification Number (string or int)
        """
        self.ein = str(ein).zfill(9)  # Pad EIN to 9 digits
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.org_data = None
        self.financials = []
    
    def fetch_organization_data(self) -> bool:
        """
        Fetch organization data from ProPublica API.
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            print(f"Fetching data for EIN: {self.ein}...")
            
            # Try the API endpoint first
            api_url = f"{self.BASE_API_URL}/organizations/{self.ein}.json"
            response = self.session.get(api_url, timeout=10)
            
            if response.status_code == 200:
                self.org_data = response.json()
                print(f"✓ Successfully retrieved organization data from API")
                return True
            else:
                print(f"✗ API returned status code {response.status_code}")
                return False
                
        except requests.exceptions.RequestException as e:
            print(f"✗ Error fetching data: {e}")
            return False
    
    def scrape_web_page(self) -> bool:
        """
        Scrape financial data from the organization's web page.
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            print(f"Scraping web page for organization {self.ein}...")
            
            url = f"{self.BASE_WEB_URL}/organizations/{self.ein}"
            response = self.session.get(url, timeout=10)
            
            if response.status_code != 200:
                print(f"✗ Web page returned status code {response.status_code}")
                return False
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Look for financial data in tables
            tables = soup.find_all('table')
            
            if not tables:
                print("✗ No tables found on page")
                return False
            
            print(f"✓ Found {len(tables)} table(s) on page")
            
            # Parse financial summary table
            self._parse_financial_tables(soup)
            
            return len(self.financials) > 0
            
        except requests.exceptions.RequestException as e:
            print(f"✗ Error scraping web page: {e}")
            return False
    
    def _parse_financial_tables(self, soup: BeautifulSoup):
        """
        Parse financial data from HTML tables.
        
        Args:
            soup: BeautifulSoup object of the page
        """
        # Look for tables containing financial data
        tables = soup.find_all('table', class_=['table', 'table-striped', 'table-condensed'])
        
        for table in tables:
            rows = table.find_all('tr')
            
            for row in rows:
                cells = row.find_all(['td', 'th'])
                
                if len(cells) >= 2:
                    # Check if row contains year or financial data
                    first_col = cells[0].get_text(strip=True)
                    
                    if 'revenue' in first_col.lower() or 'expense' in first_col.lower():
                        # This might be a header or a data row
                        for i in range(1, len(cells)):
                            value_text = cells[i].get_text(strip=True)
                            
                            try:
                                # Try to extract financial values
                                if value_text and value_text != '-':
                                    financial_item = {
                                        'category': first_col,
                                        'value': value_text,
                                        'year': None
                                    }
                                    self.financials.append(financial_item)
                            except ValueError:
                                continue
    
    def extract_financial_summary(self) -> List[Dict]:
        """
        Extract revenue and expense data from API response.
        
        Returns:
            List of dictionaries containing year, revenue, and expenses
        """
        if not self.org_data:
            return []
        
        financial_summary = []
        
        # Extract filings from the API response
        if 'filings_with_data' in self.org_data:
            for filing in self.org_data['filings_with_data']:
                try:
                    year = int(filing.get('tax_year', 0))
                    revenue = filing.get('revenue', None)
                    expenses = filing.get('expenses', None)
                    
                    # Convert to int if they're strings with commas
                    if isinstance(revenue, str):
                        revenue = int(revenue.replace(',', '')) if revenue else None
                    if isinstance(expenses, str):
                        expenses = int(expenses.replace(',', '')) if expenses else None
                    
                    if year > 0:
                        financial_summary.append({
                            'year': year,
                            'revenue': revenue,
                            'expenses': expenses,
                            'net_income': (revenue - expenses) if revenue and expenses else None
                        })
                except (ValueError, TypeError) as e:
                    print(f"Warning: Could not parse filing data: {e}")
                    continue
        
        # Sort by year (oldest first)
        financial_summary.sort(key=lambda x: x['year'])
        
        return financial_summary
    
    def get_org_info(self) -> Dict:
        """
        Extract organization info from API response.
        
        Returns:
            Dictionary with organization information
        """
        if not self.org_data:
            return {}
        
        return {
            'name': self.org_data.get('name', 'N/A'),
            'ein': self.org_data.get('ein', self.ein),
            'city': self.org_data.get('city', 'N/A'),
            'state': self.org_data.get('state', 'N/A'),
            'category': self.org_data.get('category', 'N/A'),
            'url': self.org_data.get('url', 'N/A')
        }
    
    def export_to_csv(self, filename: str = None) -> str:
        """
        Export financial data to CSV file.
        
        Args:
            filename: Output CSV filename (optional)
            
        Returns:
            str: Path to the created CSV file
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"nonprofit_financials_{self.ein}_{timestamp}.csv"
        
        financial_data = self.extract_financial_summary()
        org_info = self.get_org_info()
        
        if not financial_data:
            print("✗ No financial data to export")
            return None
        
        try:
            with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                
                # Write organization header
                writer.writerow(['Organization Financial Data Export'])
                writer.writerow([])
                writer.writerow(['Organization Name:', org_info.get('name', 'N/A')])
                writer.writerow(['EIN:', org_info.get('ein', 'N/A')])
                writer.writerow(['State:', org_info.get('state', 'N/A')])
                writer.writerow(['Category:', org_info.get('category', 'N/A')])
                writer.writerow(['Export Date:', datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
                writer.writerow([])
                
                # Write financial data
                writer.writerow(['Year', 'Revenue', 'Expenses', 'Net Income'])
                
                for record in financial_data:
                    writer.writerow([
                        record['year'],
                        f"${record['revenue']:,.0f}" if record['revenue'] else 'N/A',
                        f"${record['expenses']:,.0f}" if record['expenses'] else 'N/A',
                        f"${record['net_income']:,.0f}" if record['net_income'] else 'N/A'
                    ])
            
            print(f"✓ Data exported to: {filename}")
            return filename
            
        except IOError as e:
            print(f"✗ Error writing to file: {e}")
            return None
    
    def print_summary(self):
        """Print a summary of the financial data to console."""
        financial_data = self.extract_financial_summary()
        org_info = self.get_org_info()
        
        if not financial_data:
            print("No financial data available")
            return
        
        print("\n" + "="*70)
        print(f"NONPROFIT FINANCIAL SUMMARY")
        print("="*70)
        print(f"Organization: {org_info.get('name', 'N/A')}")
        print(f"EIN: {org_info.get('ein', 'N/A')}")
        print(f"State: {org_info.get('state', 'N/A')}")
        print("="*70)
        print(f"{'Year':<10} {'Revenue':<20} {'Expenses':<20} {'Net Income':<20}")
        print("-"*70)
        
        for record in financial_data:
            rev = f"${record['revenue']:,.0f}" if record['revenue'] else "N/A"
            exp = f"${record['expenses']:,.0f}" if record['expenses'] else "N/A"
            net = f"${record['net_income']:,.0f}" if record['net_income'] else "N/A"
            
            print(f"{record['year']:<10} {rev:<20} {exp:<20} {net:<20}")
        
        print("="*70 + "\n")


def main():
    """Main function to run the scraper."""
    if len(sys.argv) < 2:
        print("Usage: python nonprofit_scraper.py <EIN> [output_file.csv]")
        print("Example: python nonprofit_scraper.py 60731360 nonprofit_data.csv")
        sys.exit(1)
    
    ein = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    # Create scraper instance
    scraper = NonprofitScraper(ein)
    
    # Fetch data
    if not scraper.fetch_organization_data():
        print("\n✗ Failed to retrieve organization data")
        sys.exit(1)
    
    # Print summary to console
    scraper.print_summary()
    
    # Export to CSV
    csv_file = scraper.export_to_csv(output_file)
    
    if csv_file:
        print(f"\n✓ Successfully processed nonprofit data!")
    else:
        print("\n✗ Failed to export data")
        sys.exit(1)


if __name__ == '__main__':
    main()
