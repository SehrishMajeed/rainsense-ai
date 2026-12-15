"""
NOAA GHCN-Daily Data Acquisition for RainSense AI
Downloads and parses authentic weather observations from Lahore, Pakistan
Station: PK000041640
"""

import requests
import hashlib
import json
from datetime import datetime
from pathlib import Path


class NOAADataAcquisition:
    """Fetches and parses NOAA GHCN-Daily weather data"""
    
    STATION_ID = "PK000041640"
    SOURCE_URL = "https://www.ncei.noaa.gov/pub/data/ghcn/daily/gsn/PK000041640.dly"
    METADATA_URL = "https://www.ncei.noaa.gov/pub/data/ghcn/daily/readme.txt"
    
    def __init__(self, raw_dir="data/raw"):
        self.raw_dir = Path(raw_dir)
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        
    def download_data(self):
        """Download raw .dly file from NOAA"""
        print(f"Downloading data from {self.SOURCE_URL}")
        
        response = requests.get(self.SOURCE_URL, timeout=60)
        response.raise_for_status()
        
        raw_content = response.content
        
        # Save raw file
        raw_file = self.raw_dir / f"{self.STATION_ID}.dly"
        raw_file.write_bytes(raw_content)
        
        # Calculate SHA-256 checksum
        checksum = hashlib.sha256(raw_content).hexdigest()
        
        print(f"Downloaded {len(raw_content)} bytes")
        print(f"SHA-256: {checksum}")
        
        return raw_file, checksum
    
    def parse_dly_file(self, dly_file):
        """
        Parse NOAA .dly fixed-width format
        Format specification: https://www.ncei.noaa.gov/pub/data/ghcn/daily/readme.txt
        
        Each line contains:
        - Station ID (11 chars)
        - Year (4 chars)
        - Month (2 chars)
        - Element (4 chars): TMAX, TMIN, PRCP, etc.
        - 31 days × (Value5, MFlag1, QFlag1, SFlag1)
        """
        print(f"\nParsing {dly_file}")
        
        observations = []
        
        with open(dly_file, 'r', encoding='latin-1') as f:
            for line_num, line in enumerate(f, 1):
                if len(line) < 21:
                    continue
                    
                station = line[0:11].strip()
                year = int(line[11:15])
                month = int(line[15:17])
                element = line[17:21].strip()
                
                # We only need PRCP (precipitation), TMAX (max temp), TMIN (min temp)
                if element not in ['PRCP', 'TMAX', 'TMIN']:
                    continue
                
                # Parse daily values (31 days per line)
                for day in range(1, 32):
                    pos = 21 + (day - 1) * 8
                    if pos + 8 > len(line):
                        break
                    
                    value_str = line[pos:pos+5].strip()
                    mflag = line[pos+5:pos+6].strip()
                    qflag = line[pos+6:pos+7].strip()
                    sflag = line[pos+7:pos+8].strip()
                    
                    if not value_str:
                        continue
                    
                    try:
                        value = int(value_str)
                    except ValueError:
                        continue
                    
                    # -9999 is the missing value sentinel
                    if value == -9999:
                        continue
                    
                    # Skip if quality flag indicates bad data
                    if qflag and qflag not in ['', ' ']:
                        continue
                    
                    # Create date
                    try:
                        date = datetime(year, month, day).strftime('%Y-%m-%d')
                    except ValueError:
                        # Invalid date (e.g., Feb 30)
                        continue
                    
                    observations.append({
                        'date': date,
                        'element': element,
                        'value': value,
                        'mflag': mflag,
                        'qflag': qflag,
                        'sflag': sflag
                    })
        
        print(f"Parsed {len(observations)} valid observations")
        return observations
    
    def pivot_observations(self, observations):
        """Convert long format to wide format with one row per date"""
        
        # Group by date
        date_dict = {}
        for obs in observations:
            date = obs['date']
            element = obs['element']
            value = obs['value']
            
            if date not in date_dict:
                date_dict[date] = {}
            
            date_dict[date][element] = value
        
        # Convert to list of dicts
        pivoted = []
        for date in sorted(date_dict.keys()):
            row = {'date': date}
            row.update(date_dict[date])
            pivoted.append(row)
        
        print(f"\nPivoted to {len(pivoted)} unique dates")
        
        # Count complete observations
        complete = sum(1 for row in pivoted 
                      if 'PRCP' in row and 'TMAX' in row and 'TMIN' in row)
        print(f"Dates with PRCP, TMAX, and TMIN: {complete}")
        
        return pivoted
    
    def save_observations(self, observations, checksum):
        """Save parsed observations and provenance"""
        
        # Save as JSON
        output_file = self.raw_dir / "observations.json"
        with open(output_file, 'w') as f:
            json.dump(observations, f, indent=2)
        
        print(f"\nSaved {len(observations)} observations to {output_file}")
        
        # Save provenance
        provenance = {
            'station_id': self.STATION_ID,
            'station_name': 'Lahore, Pakistan',
            'source_url': self.SOURCE_URL,
            'retrieval_timestamp': datetime.now().isoformat(),
            'sha256_checksum': checksum,
            'record_count': len(observations),
            'date_range': {
                'start': observations[0]['date'] if observations else None,
                'end': observations[-1]['date'] if observations else None
            },
            'elements': {
                'PRCP': 'Precipitation (tenths of mm)',
                'TMAX': 'Maximum temperature (tenths of degrees C)',
                'TMIN': 'Minimum temperature (tenths of degrees C)'
            },
            'dataset_doi': '10.7289/V5D21VHZ',
            'methodology_paper': {
                'citation': 'Menne et al. (2012), An Overview of the Global Historical Climatology Network-Daily Database',
                'doi': '10.1175/JTECH-D-11-00103.1'
            }
        }
        
        provenance_file = self.raw_dir / "provenance.json"
        with open(provenance_file, 'w') as f:
            json.dump(provenance, f, indent=2)
        
        print(f"Saved provenance to {provenance_file}")
        
        return output_file, provenance_file
    
    def run(self):
        """Execute complete data acquisition pipeline"""
        print("=" * 60)
        print("NOAA GHCN-Daily Data Acquisition")
        print(f"Station: {self.STATION_ID} (Lahore, Pakistan)")
        print("=" * 60)
        
        # Download
        raw_file, checksum = self.download_data()
        
        # Parse
        observations = self.parse_dly_file(raw_file)
        
        # Pivot
        pivoted = self.pivot_observations(observations)
        
        # Save
        output_file, provenance_file = self.save_observations(pivoted, checksum)
        
        print("\n" + "=" * 60)
        print("Data acquisition complete!")
        print("=" * 60)
        
        return pivoted


if __name__ == "__main__":
    acquirer = NOAADataAcquisition()
    data = acquirer.run()
