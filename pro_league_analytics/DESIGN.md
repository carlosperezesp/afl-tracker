---
name: Pro-League Analytics
colors:
  surface: '#f5f7fb'
  surface-dim: '#f5f7fb'
  surface-bright: '#cbd5e1'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#eef3f8'
  surface-container: '#ffffff'
  surface-container-high: '#e6edf5'
  surface-container-highest: '#dbe5f0'
  on-surface: '#172033'
  on-surface-variant: '#5f6f82'
  inverse-surface: '#172033'
  inverse-on-surface: '#313030'
  outline: '#7b8794'
  outline-variant: '#c8d3df'
  surface-tint: '#1f5f99'
  primary: '#1f5f99'
  on-primary: '#ffffff'
  primary-container: '#d9e8fb'
  on-primary-container: '#365a86'
  inverse-primary: '#485f83'
  secondary: '#ffffff'
  on-secondary: '#172033'
  secondary-container: '#f4c430'
  on-secondary-container: '#4c3b00'
  tertiary: '#bf5a2c'
  on-tertiary: '#4e250d'
  tertiary-container: '#ffe5d6'
  on-tertiary-container: '#8a3f1f'
  error: '#b42318'
  on-error: '#ffffff'
  error-container: '#fee4e2'
  on-error-container: '#7a271a'
  primary-fixed: '#e8f1ff'
  primary-fixed-dim: '#1f5f99'
  on-primary-fixed: '#0f2748'
  on-primary-fixed-variant: '#365a86'
  secondary-fixed: '#8a6800'
  secondary-fixed-dim: '#d6a900'
  on-secondary-fixed: '#302400'
  on-secondary-fixed-variant: '#675300'
  tertiary-fixed: '#ffe8dc'
  tertiary-fixed-dim: '#bf5a2c'
  on-tertiary-fixed: '#4a1d08'
  on-tertiary-fixed-variant: '#8f4d24'
  background: '#f5f7fb'
  on-background: '#172033'
  surface-variant: '#dbe5f0'
typography:
  display-lg:
    fontFamily: Hanken Grotesk
    fontSize: 48px
    fontWeight: '800'
    lineHeight: 56px
    letterSpacing: 0
  display-lg-mobile:
    fontFamily: Hanken Grotesk
    fontSize: 36px
    fontWeight: '800'
    lineHeight: 42px
    letterSpacing: 0
  headline-md:
    fontFamily: Hanken Grotesk
    fontSize: 24px
    fontWeight: '700'
    lineHeight: 32px
  stat-huge:
    fontFamily: JetBrains Mono
    fontSize: 40px
    fontWeight: '700'
    lineHeight: 40px
  body-md:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  label-caps:
    fontFamily: JetBrains Mono
    fontSize: 12px
    fontWeight: '600'
    lineHeight: 16px
    letterSpacing: 0.05em
  caption:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 16px
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  base: 8px
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
  xl: 40px
  grid-gutter: 16px
  container-margin: 24px
---

## Brand & Style

The design system is engineered for the high-intensity world of professional AFL analytics. It bridges the gap between raw biometric data and elite coaching insights. The brand personality is **Analytical, Authoritative, and Competitive**, designed to evoke a "war room" atmosphere where every micro-movement is quantified.

The visual style is **Modern Corporate mixed with High-Contrast Data Visualization**. It now uses a light, match-day analytics foundation with white data surfaces, soft blue containers, and restrained gold accents for first-place and winner states. The aesthetic is precision-focused, favoring sharp execution, subtle glassmorphism for overlays, and a dense information architecture that stays readable in daylight.

## Colors

This design system uses **Clear Blue (#1F5F99)** as its primary structural anchor, representing trust and analytical clarity. **Gold (#F4C430)** is used sparingly but impactfully for leaders, winners, active states, and elite performance metrics.

The color system is optimized for a **Light Mode** default with high contrast on dense data views.
- **Light Background:** Used for the app shell and page foundation.
- **Secondary Gold:** Used for primary CTAs, active states, and top-tier indicators.
- **White Surfaces:** Used for cards and tables, with blue-tinted containers for hierarchy.
- **Functional Accents:** Success Green and Danger Red are reserved strictly for statistical trends (e.g., +5% disposal efficiency) and critical alerts.

## Typography

The typographic hierarchy distinguishes between **Executive Summary** and **Raw Data**. 

1. **Headlines (Hanken Grotesk):** A sharp, contemporary sans-serif used for player names and section headers. It provides a confident, athletic tone.
2. **Body (Inter):** Used for scout notes and descriptive text to ensure maximum readability at small sizes.
3. **Data & Stats (JetBrains Mono):** A monospaced font used for all numerical values, player ratings, and coordinates. Monospacing ensures that numbers align perfectly in tables and comparison views, aiding rapid scanning of performance shifts.

All labels and meta-data should be set in JetBrains Mono to reinforce the technical, "player-tracking" nature of the application.

## Layout & Spacing

The design system employs a **12-column fluid grid** for desktop and a **single-column scroll** for mobile. The layout is designed for high data density, minimizing whitespace in favor of efficient information delivery.

- **The 8px Rule:** All spacing, padding, and margins must be multiples of 8px (or 4px for tight internal component spacing).
- **Dashboard Layout:** Utilizes a fixed left-hand navigation rail with a fluid central stage for data visualizations.
- **Density:** High density is preferred for player comparison views, using 16px gutters to allow as many data points as possible to remain "above the fold."
- **Mobile Reflow:** On mobile devices, side-by-side stats reflow into vertical stacks, and secondary charts are hidden behind horizontal "overflow" tabs.

## Elevation & Depth

Hierarchy is established through **Tonal Layering** rather than traditional shadows. This maintains a clean, modern digital feel suitable for a data-centric tool.

- **Level 0 (Background):** Primary Navy (#011F3F).
- **Level 1 (Card/Surface):** Surface Navy (#0A2A4D) with a subtle 1px border (#1A3A5D).
- **Level 2 (Active/Hover):** A subtle Gold inner-glow or high-contrast border.
- **Glassmorphism:** Used for persistent headers and filter bars. Apply a `backdrop-filter: blur(12px)` with 80% opacity on the Surface Navy color to create a sense of depth without cluttering the view.
- **Shadows:** Only used for "floating" elements like tooltips or context menus, using a tight, dark-blue shadow (0px 4px 12px rgba(0,0,0,0.4)).

## Shapes

The shape language is **Technical and Precise**. The design system uses a "Soft" (Level 1) rounding approach.

- **Buttons & Inputs:** 0.25rem (4px) corner radius. This sharp-but-not-jagged look communicates precision engineering.
- **Player Cards:** 0.5rem (8px) corner radius to differentiate them as larger structural containers.
- **Progress Rings:** Always perfect circles, using stroke-dasharray to visualize data.
- **Interactive States:** Use "cut corner" or "chamfered" motifs sparingly on button hovers to evoke a futuristic, tactical feel.

## Components

### Performance Cards
The central unit of the UI. Cards should feature a 1px border and use the Surface Navy color. They must include a clear header area for the metric name (Label-Caps) and a primary value area (Stat-Huge).

### Progress Rings (0-100)
Used for player ratings. The base track is a low-opacity navy, with the active progress stroke in Gold. For ratings below 40, the stroke may shift to Danger Red.

### Statistical Charts
All line and bar charts should use a Gold primary stroke. Grid lines should be faint (#1A3A5D) to ensure the data remains the focus. Use JetBrains Mono for all axis labels.

### Buttons
- **Primary:** Solid Gold background with Navy text. Bold, uppercase.
- **Secondary:** Ghost style with a Gold border and Gold text.
- **Tertiary:** All caps, JetBrains Mono, with an underline on hover.

### Inputs
Dark backgrounds with a 1px border. Focus state is a Gold border with a subtle outer glow. Placeholders should be in a muted grey-blue.

### Trend Indicators
Small, pill-shaped chips containing an icon (arrow up/down) and a percentage. Background color is low-opacity Green or Red based on the trend direction.
