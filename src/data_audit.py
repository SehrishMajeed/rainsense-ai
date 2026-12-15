"""
Data Integrity Audit for RainSense AI
Verifies dataset compliance with NOAA GHCN-Daily documentation
"""

import json
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict


class DataAuditor:
    """Audits dataset for integrity issues"""
    
    def __init__(self, raw_dir="data/raw", processed_dir="data/processed"):
        self.raw_dir = Path(raw_dir)
        self.processed_dir = Path(processed_dir)
        self.issues = []
        self.warnings = []
    
    def load_raw_observations(self):
        """Load raw observations"""
        obs_file = self.raw_dir / "observations.json"
        with open(obs_file, 'r') as f:
            observations = json.load(f)
        return observations
    
    def load_processed_dataset(self):
        """Load processed dataset"""
        csv_file = self.processed_dir / "rainfall_classification.csv"
        
        dataset = []
        with open(csv_file, 'r') as f:
            header = f.readline().strip().split(',')
            for line in f:
                values = line.strip().split(',')
                row = dict(zip(header, values))
                dataset.append(row)
        
        return dataset, header
    
    def audit_raw_observations(self, observations):
        """Audit raw observations for NOAA compliance"""
        print("=" * 70)
        print("AUDIT 1: RAW OBSERVATIONS")
        print("=" * 70)
        
        # Check for dates with all three required elements
        complete_obs = [obs for obs in observations 
                       if all(k in obs for k in ['PRCP', 'TMAX', 'TMIN'])]
        
        print(f"\nTotal dates: {len(observations)}")
        print(f"Complete observations (PRCP+TMAX+TMIN): {len(complete_obs)}")
        
        # Check PRCP values
        prcp_obs = [obs for obs in observations if 'PRCP' in obs]
        prcp_values = [obs['PRCP'] for obs in prcp_obs]
        
        print(f"\nPrecipitation observations: {len(prcp_obs)}")
        print(f"  Min PRCP value: {min(prcp_values)}")
        print(f"  Max PRCP value: {max(prcp_values)}")
        
        # According to NOAA docs, PRCP is in tenths of mm
        # 0 = no precipitation, positive values = precipitation
        # -9999 should have been filtered out as missing
        
        negative_prcp = [v for v in prcp_values if v < 0 and v != -9999]
        if negative_prcp:
            self.issues.append(f"Found {len(negative_prcp)} negative PRCP values (not -9999)")
        
        # Check temperature values
        tmax_obs = [obs for obs in observations if 'TMAX' in obs]
        tmin_obs = [obs for obs in observations if 'TMIN' in obs]
        
        tmax_values = [obs['TMAX'] for obs in tmax_obs]
        tmin_values = [obs['TMIN'] for obs in tmin_obs]
        
        print(f"\nTemperature observations:")
        print(f"  TMAX: {len(tmax_obs)} (range: {min(tmax_values)} to {max(tmax_values)} tenths °C)")
        print(f"  TMIN: {len(tmin_obs)} (range: {min(tmin_values)} to {max(tmin_values)} tenths °C)")
        
        # Check for unrealistic temperatures (Lahore climate)
        # TMAX should be roughly -50 to 500 (tenths of °C = -5°C to 50°C)
        # TMIN should be roughly -100 to 400 (tenths of °C = -10°C to 40°C)
        
        extreme_tmax = [v for v in tmax_values if v < -100 or v > 600]
        extreme_tmin = [v for v in tmin_values if v < -150 or v > 500]
        
        if extreme_tmax:
            self.warnings.append(f"Found {len(extreme_tmax)} extreme TMAX values")
        if extreme_tmin:
            self.warnings.append(f"Found {len(extreme_tmin)} extreme TMIN values")
        
        return complete_obs
    
    def audit_date_continuity(self, observations):
        """Check for date gaps"""
        print("\n" + "=" * 70)
        print("AUDIT 2: DATE CONTINUITY")
        print("=" * 70)
        
        dates = sorted([obs['date'] for obs in observations])
        
        print(f"\nDate range: {dates[0]} to {dates[-1]}")
        
        # Calculate expected vs actual date count
        start_date = datetime.strptime(dates[0], '%Y-%m-%d')
        end_date = datetime.strptime(dates[-1], '%Y-%m-%d')
        expected_days = (end_date - start_date).days + 1
        actual_days = len(dates)
        missing_days = expected_days - actual_days
        
        print(f"Expected days: {expected_days}")
        print(f"Actual days: {actual_days}")
        print(f"Missing days: {missing_days} ({100*missing_days/expected_days:.1f}%)")
        
        # Find gaps larger than 30 days
        large_gaps = []
        for i in range(len(dates) - 1):
            d1 = datetime.strptime(dates[i], '%Y-%m-%d')
            d2 = datetime.strptime(dates[i + 1], '%Y-%m-%d')
            gap = (d2 - d1).days - 1
            if gap > 30:
                large_gaps.append((dates[i], dates[i + 1], gap))
        
        if large_gaps:
            print(f"\nLarge gaps (>30 days): {len(large_gaps)}")
            for start, end, gap in large_gaps[:5]:
                print(f"  {start} to {end}: {gap} days")
            if len(large_gaps) > 5:
                print(f"  ... and {len(large_gaps) - 5} more")
        
        return dates, missing_days
    
    def audit_next_day_labels(self, observations):
        """Verify next-day label alignment"""
        print("\n" + "=" * 70)
        print("AUDIT 3: NEXT-DAY LABEL ALIGNMENT")
        print("=" * 70)
        
        # Create date index
        date_index = {obs['date']: obs for obs in observations}
        
        valid_pairs = 0
        invalid_pairs = 0
        label_errors = []
        
        for obs in observations:
            date_obj = datetime.strptime(obs['date'], '%Y-%m-%d')
            next_date = (date_obj + timedelta(days=1)).strftime('%Y-%m-%d')
            
            if next_date in date_index:
                valid_pairs += 1
                
                # Check if next day has PRCP
                next_obs = date_index[next_date]
                if 'PRCP' not in next_obs:
                    invalid_pairs += 1
                    label_errors.append(f"Date {obs['date']}: next day {next_date} missing PRCP")
            
        print(f"\nDates with valid next-day: {valid_pairs}")
        print(f"Dates without valid next-day: {len(observations) - valid_pairs}")
        
        if label_errors:
            print(f"\nLabel errors found: {len(label_errors)}")
            for error in label_errors[:5]:
                print(f"  {error}")
        
        return valid_pairs
    
    def audit_processed_dataset(self, dataset, raw_observations):
        """Verify processed dataset correctness"""
        print("\n" + "=" * 70)
        print("AUDIT 4: PROCESSED DATASET INTEGRITY")
        print("=" * 70)
        
        print(f"\nProcessed samples: {len(dataset)}")
        
        # Create raw date index
        raw_index = {obs['date']: obs for obs in raw_observations}
        
        # Check sample labels
        unit_errors = []
        label_errors = []
        
        for i, row in enumerate(dataset):
            date = row['date']
            
            # Verify raw data exists
            if date not in raw_index:
                self.issues.append(f"Row {i}: date {date} not in raw data")
                continue
            
            raw_obs = raw_index[date]
            
            # Verify unit conversion: TMAX
            # Raw is in tenths of °C, processed should be in °C
            if 'TMAX' in raw_obs and 'TMAX' in row:
                expected_tmax = raw_obs['TMAX'] / 10.0
                actual_tmax = float(row['TMAX'])
                if abs(expected_tmax - actual_tmax) > 0.15:  # Allow 0.15°C rounding error
                    unit_errors.append(f"Date {date}: TMAX mismatch")
            
            # Verify unit conversion: PRCP
            # Raw is in tenths of mm, processed should be in mm
            if 'PRCP' in raw_obs and 'PRCP' in row:
                expected_prcp = raw_obs['PRCP'] / 10.0
                actual_prcp = float(row['PRCP'])
                if abs(expected_prcp - actual_prcp) > 0.15:  # Allow 0.15mm rounding error
                    unit_errors.append(f"Date {date}: PRCP mismatch")
            
            # Verify NEXT_DAY_RAIN label
            date_obj = datetime.strptime(date, '%Y-%m-%d')
            next_date = (date_obj + timedelta(days=1)).strftime('%Y-%m-%d')
            
            if next_date in raw_index:
                next_raw = raw_index[next_date]
                if 'PRCP' in next_raw:
                    # NOAA PRCP is in tenths of mm
                    next_prcp_mm = next_raw['PRCP'] / 10.0
                    expected_label = 1 if next_prcp_mm >= 0.1 else 0
                    actual_label = int(row['NEXT_DAY_RAIN'])
                    
                    if expected_label != actual_label:
                        label_errors.append({
                            'date': date,
                            'next_date': next_date,
                            'next_prcp_raw': next_raw['PRCP'],
                            'next_prcp_mm': next_prcp_mm,
                            'expected_label': expected_label,
                            'actual_label': actual_label
                        })
        
        if unit_errors:
            print(f"\n⚠️  Unit conversion errors: {len(unit_errors)}")
            for error in unit_errors[:5]:
                print(f"  {error}")
            self.issues.append(f"Found {len(unit_errors)} unit conversion errors")
        else:
            print("\n✓ Unit conversions verified")
        
        if label_errors:
            print(f"\n⚠️  Next-day label errors: {len(label_errors)}")
            for error in label_errors[:5]:
                print(f"  Date {error['date']}: next={error['next_date']}, "
                      f"raw={error['next_prcp_raw']}tenths, mm={error['next_prcp_mm']:.1f}, "
                      f"expected={error['expected_label']}, actual={error['actual_label']}")
            self.issues.append(f"Found {len(label_errors)} next-day label errors")
        else:
            print("✓ Next-day labels verified")
        
        # Check class distribution
        rain_count = sum(1 for row in dataset if int(row['NEXT_DAY_RAIN']) == 1)
        no_rain_count = len(dataset) - rain_count
        
        print(f"\nClass distribution:")
        print(f"  Rain (1): {rain_count} ({100*rain_count/len(dataset):.2f}%)")
        print(f"  No rain (0): {no_rain_count} ({100*no_rain_count/len(dataset):.2f}%)")
        
        return unit_errors, label_errors
    
    def audit_rolling_windows(self, dataset, raw_observations):
        """Verify rolling window calculations"""
        print("\n" + "=" * 70)
        print("AUDIT 5: ROLLING WINDOW INTEGRITY")
        print("=" * 70)
        
        raw_index = {obs['date']: obs for obs in raw_observations}
        
        rolling_errors = []
        
        for i, row in enumerate(dataset[:100]):  # Sample check
            date = row['date']
            date_obj = datetime.strptime(date, '%Y-%m-%d')
            
            # Check PRCP_PREV_1
            prev_1_date = (date_obj - timedelta(days=1)).strftime('%Y-%m-%d')
            if prev_1_date in raw_index and 'PRCP' in raw_index[prev_1_date]:
                expected = raw_index[prev_1_date]['PRCP'] / 10.0
                actual = float(row['PRCP_PREV_1'])
                if abs(expected - actual) > 0.15:
                    rolling_errors.append(f"Date {date}: PRCP_PREV_1 mismatch")
            
            # Check PRCP_3DAY_SUM
            prcp_3day_sum = 0
            for days_back in range(1, 4):
                pd = (date_obj - timedelta(days=days_back)).strftime('%Y-%m-%d')
                if pd in raw_index and 'PRCP' in raw_index[pd]:
                    prcp_3day_sum += raw_index[pd]['PRCP'] / 10.0
            
            actual_3day = float(row['PRCP_3DAY_SUM'])
            if abs(prcp_3day_sum - actual_3day) > 0.3:  # Allow some rounding
                rolling_errors.append(f"Date {date}: PRCP_3DAY_SUM mismatch")
        
        if rolling_errors:
            print(f"\n⚠️  Rolling window errors in sample: {len(rolling_errors)}")
            for error in rolling_errors[:5]:
                print(f"  {error}")
            self.warnings.append(f"Found potential rolling window issues")
        else:
            print("\n✓ Rolling window calculations verified (sample check)")
    
    def suggest_improvements(self, complete_obs, valid_next_day_pairs):
        """Suggest dataset improvements"""
        print("\n" + "=" * 70)
        print("AUDIT 6: IMPROVEMENT SUGGESTIONS")
        print("=" * 70)
        
        print(f"\nCurrent pipeline:")
        print(f"  Complete observations: {len(complete_obs)}")
        print(f"  Valid next-day pairs: {valid_next_day_pairs}")
        print(f"  V1 processed samples: 2,666 (with historical features)")
        print(f"  V2 processed samples: 3,850 (simplified features)")
        print(f"  V2 sample retention: {100*3850/len(complete_obs):.1f}%")
        
        print(f"\nSimplified feature set (no historical features):")
        print(f"  Potential samples: ~{valid_next_day_pairs}")
        print(f"  Features: TMAX, TMIN, TEMP_RANGE, PRCP, SEASON_SIN, SEASON_COS")
        print(f"  Target: NEXT_DAY_RAIN")
        
        if valid_next_day_pairs >= 5000:
            print(f"\n✓ Can achieve 5,000+ target with simplified features")
        elif valid_next_day_pairs >= 1500:
            print(f"\n✓ Can meet 1,500 minimum with simplified features")
        else:
            print(f"\n⚠️  May not meet 1,500 minimum even with simplification")
    
    def run(self):
        """Execute complete audit"""
        print("\n" + "=" * 70)
        print("RAINSENSE AI - DATA INTEGRITY AUDIT")
        print("=" * 70)
        
        # Load data
        raw_observations = self.load_raw_observations()
        dataset, header = self.load_processed_dataset()
        
        # Run audits
        complete_obs = self.audit_raw_observations(raw_observations)
        dates, missing_days = self.audit_date_continuity(complete_obs)
        valid_pairs = self.audit_next_day_labels(complete_obs)
        unit_errors, label_errors = self.audit_processed_dataset(dataset, raw_observations)
        self.audit_rolling_windows(dataset, raw_observations)
        self.suggest_improvements(complete_obs, valid_pairs)
        
        # Final report
        print("\n" + "=" * 70)
        print("AUDIT SUMMARY")
        print("=" * 70)
        
        if self.issues:
            print(f"\n❌ CRITICAL ISSUES: {len(self.issues)}")
            for issue in self.issues:
                print(f"  - {issue}")
        else:
            print("\n✓ No critical issues found")
        
        if self.warnings:
            print(f"\n⚠️  WARNINGS: {len(self.warnings)}")
            for warning in self.warnings:
                print(f"  - {warning}")
        
        print("\n" + "=" * 70)
        
        return {
            'complete_observations': len(complete_obs),
            'valid_next_day_pairs': valid_pairs,
            'current_samples': len(dataset),
            'issues': self.issues,
            'warnings': self.warnings
        }


if __name__ == "__main__":
    auditor = DataAuditor()
    results = auditor.run()
