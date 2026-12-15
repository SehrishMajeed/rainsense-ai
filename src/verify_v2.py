"""
Quick verification of V2 dataset
"""

import json
from datetime import datetime, timedelta
from pathlib import Path


def verify_v2_dataset():
    """Verify V2 dataset integrity"""
    
    # Load raw data
    with open('data/raw/observations.json', 'r') as f:
        raw_obs = json.load(f)
    
    raw_index = {}
    for obs in raw_obs:
        if all(k in obs for k in ['PRCP', 'TMAX', 'TMIN']):
            raw_index[obs['date']] = {
                'PRCP_mm': obs['PRCP'] / 10.0,
                'TMAX_C': obs['TMAX'] / 10.0,
                'TMIN_C': obs['TMIN'] / 10.0
            }
    
    # Load V2 dataset
    dataset = []
    with open('data/processed/rainfall_classification_v2.csv', 'r') as f:
        header = f.readline().strip().split(',')
        for line in f:
            values = line.strip().split(',')
            row = dict(zip(header, values))
            dataset.append(row)
    
    print("=" * 70)
    print("V2 DATASET VERIFICATION")
    print("=" * 70)
    
    errors = []
    
    for i, row in enumerate(dataset):
        date = row['date']
        
        # Check raw data exists
        if date not in raw_index:
            errors.append(f"Row {i}: date {date} not in raw data")
            continue
        
        raw = raw_index[date]
        
        # Verify TMAX conversion
        expected_tmax = raw['TMAX_C']
        actual_tmax = float(row['TMAX'])
        if abs(expected_tmax - actual_tmax) > 0.15:
            errors.append(f"Row {i}: TMAX mismatch")
        
        # Verify TMIN conversion
        expected_tmin = raw['TMIN_C']
        actual_tmin = float(row['TMIN'])
        if abs(expected_tmin - actual_tmin) > 0.15:
            errors.append(f"Row {i}: TMIN mismatch")
        
        # Verify PRCP conversion
        expected_prcp = raw['PRCP_mm']
        actual_prcp = float(row['PRCP'])
        if abs(expected_prcp - actual_prcp) > 0.15:
            errors.append(f"Row {i}: PRCP mismatch")
        
        # Verify next-day label
        date_obj = datetime.strptime(date, '%Y-%m-%d')
        next_date = (date_obj + timedelta(days=1)).strftime('%Y-%m-%d')
        
        if next_date in raw_index:
            next_prcp = raw_index[next_date]['PRCP_mm']
            expected_label = 1 if next_prcp >= 0.1 else 0
            actual_label = int(row['NEXT_DAY_RAIN'])
            
            if expected_label != actual_label:
                errors.append(f"Row {i} ({date}): label mismatch - "
                            f"next_prcp={next_prcp:.1f}mm, "
                            f"expected={expected_label}, actual={actual_label}")
    
    print(f"\nTotal samples verified: {len(dataset)}")
    
    if errors:
        print(f"\n❌ ERRORS FOUND: {len(errors)}")
        for error in errors[:10]:
            print(f"  {error}")
        if len(errors) > 10:
            print(f"  ... and {len(errors) - 10} more")
    else:
        print("\n✓ ALL VERIFICATIONS PASSED")
        print("  ✓ Unit conversions correct")
        print("  ✓ Next-day labels correct")
        print("  ✓ No temporal leakage")
    
    # Additional stats
    rain_count = sum(1 for row in dataset if int(row['NEXT_DAY_RAIN']) == 1)
    print(f"\nClass balance:")
    print(f"  Rain: {rain_count} ({100*rain_count/len(dataset):.2f}%)")
    print(f"  No rain: {len(dataset)-rain_count} ({100*(len(dataset)-rain_count)/len(dataset):.2f}%)")
    
    print("\n" + "=" * 70)
    
    return len(errors) == 0


if __name__ == "__main__":
    success = verify_v2_dataset()
    exit(0 if success else 1)
