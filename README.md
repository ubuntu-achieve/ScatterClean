# ScatterCleaner

<div align="center">
  Language:
  🇺🇸 <b>English</b> | <a href="README_zh.md">🇨🇳 简体中文</a>
</div>


> ScatterCleaner is an interactive scientific data cleaning and fitting tool developed using Python (Tkinter + Matplotlib). It is specifically designed for scientific research scenarios involving outliers and requiring manual data point filtering, and supports batch polygon removal, fitting to various regression models, and chart preview.

## Key Features

1. Interactive Data Cleaning:
   - Supports removing single outlier data points via **Left-click + Delete**;
   - Supports drawing polygons via **Right-click continuous clicking**, closing the shape via **Left-click**, and then **clicking Delete** to batch remove points within the selected area;
   - Provides **Undo (Ctrl+Z) / Redo (Ctrl+Shift+Z)** functions to prevent accidental operations;
2. Multi-format Data Loading Support:
   - Supports loading tabular data in **.xlsx and .csv** formats;
   - Intelligently identifies **multi-Sheet and multi-column** files, providing a window to manually select X/Y input data (currently supports selecting sheet names and headers only; data preview is not yet supported);
3. Fitting Analysis:
   - Built-in four regression models: **Linear ($y=ax+b$), Exponential ($y=ae^{bx}$), Logarithmic ($y=a\ln (x)+b$), and Polynomial ($y=ax^2+bx+c$)**;
   - Supports **custom manual setting** for any single or multiple parameters of a, b, and c;
   - Real-time **display of regression equation and $R^2$ value**;
   - Supports **residual threshold** settings to automatically highlight (in red) data points deviating significantly from the regression line;
4. English Plotting Support:
   - Supports switching between **Linear/Logarithmic axes** for X and Y;
   - Supports setting axis ranges;
   - Supports swapping X and Y axes;
5. Data Export:
   - Export cleaned CSV files (retains original row structure, with deleted data left empty);
   - Export PNG images of the current processing state;

## TODO List

- [ ] Support Chinese plotting
- [ ] Support custom plot styling
- [ ] Support fitting with more complex formulas
- [ ] Support import file preview
- [ ] Optimize the experience for multi-sheet and multi-column tabular data; support real-time data source switching after import
- [ ] Optimize I/O performance and startup speed
- [ ] Support multi-source data plotting
- [ ] Support manual box selection of scatter points and splitting them into different categories