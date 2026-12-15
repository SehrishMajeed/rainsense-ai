# Third-Party Code and Resources

This document tracks third-party code, libraries, and resources used in RainSense AI.

## Data Sources

### NOAA GHCN-Daily Dataset
- **Source**: NOAA National Centers for Environmental Information
- **URL**: https://www.ncei.noaa.gov/pub/data/ghcn/daily/
- **Station**: PK000041640 (Lahore, Pakistan)
- **License**: Public domain (U.S. Government work)
- **DOI**: 10.7289/V5D21VHZ
- **Citation**: Menne, M.J., I. Durre, R.S. Vose, B.E. Gleason, and T.G. Houston, 2012: An Overview of the Global Historical Climatology Network-Daily Database. Journal of Atmospheric and Oceanic Technology, 29, 897-910. DOI: 10.1175/JTECH-D-11-00103.1
- **Usage**: Raw weather observations for model training

## Python Libraries

All Python dependencies are standard open-source libraries:

- **pandas** - Data manipulation (BSD 3-Clause License)
- **numpy** - Numerical computing (BSD 3-Clause License)
- **scikit-learn** - Machine learning algorithms (BSD 3-Clause License)
- **flask** - Web framework (BSD 3-Clause License)
- **matplotlib** - Plotting library (PSF-based License)
- **seaborn** - Statistical visualization (BSD 3-Clause License)
- **pytest** - Testing framework (MIT License)
- **joblib** - Model serialization (BSD 3-Clause License)
- **requests** - HTTP library (Apache 2.0 License)

## Implementation References

### NOAA Data Format Parsing
- **Source**: NOAA GHCN-Daily readme.txt
- **URL**: https://www.ncei.noaa.gov/pub/data/ghcn/daily/readme.txt
- **License**: Public domain (U.S. Government work)
- **Usage**: Fixed-width format specification for .dly file parsing

### Scikit-learn Examples
- **Source**: Scikit-learn documentation
- **URL**: https://scikit-learn.org/stable/auto_examples/
- **License**: BSD 3-Clause License
- **Usage**: Reference for classifier implementations and best practices

## Frontend Libraries

- **Chart.js** - Data visualization (MIT License)
- **Lucide Icons** - Icon set (ISC License)
- **GSAP** - Motion and selective scroll-trigger choreography (Standard license; see greensock.com/licensing)

## Notes

- No complete third-party projects were copied or cloned
- All implementations are original work using standard libraries
- Data preprocessing, feature engineering, and model training are independently executed
- No pretrained models are downloaded or used
- All academic citations and data sources are properly attributed
