---
name: "DSA Quest"
description: "A tactile, interactive design system for a clean, minimal gamified coding practice tracker built on warm paper surfaces, burnished gold progression, and high-contrast ink."
---

## Overview

DSA Quest is a focused, gamified coding practice and placement-prep workspace. It replaces flat, static utility screens with a tactile, responsive interface where every interaction—logging a solve, inspecting a skill tree node, hovering an activity heatmap cell, or claiming a boss rematch—feels immediate and rewarding without visual noise, mascots, or confetti.

The design language pairs **Tactile Minimalism** with **Precision Telemetry**: crisp white and warm-paper surfaces keep cognitive load low, burnished gold marks progression and mastery, and tabular monospace numerals make XP, streaks, and rank thresholds scannable at a glance.

## Colors

Warm stone neutrals (`#1E1B17`, `#4F4535`) anchor all reading surfaces and body copy, while **Burnished Gold** (`#B8860B`) and its tonal ramp signal earned mastery, active progress, and primary actions. Even on the highest Skill Tree tier (`skill-advanced: "#E5BE53"`), text remains dark ink (`#1E1B17`) rather than white-on-gold to preserve effortless readability.

- **Brand Gold & Mastery Ramp:** Preserves `#B8860B` for primary progress fills and earned states, paired with `#FAF3DC` (`gold-soft`) and `#7C5800` (`gold-dark`) for accessible contrast.
- **Skill Tree States:** Five distinct surface/border combinations (`skill-locked` through `skill-advanced`) ensure progression is unmistakable by both tone and border weight.
- **Activity Heatmap:** Five-step intensity ramp (`heatmap-0` to `heatmap-4`) mapping daily XP from idle white to peak gold.

```yaml
colors:
  gold: "#B8860B"
  gold-soft: "#FAF3DC"
  gold-dark: "#7C5800"
  skill-locked: "#F5F4F0"
  skill-basic: "#FCF7E6"
  skill-intermediate: "#F6E7B8"
  skill-advanced: "#E5BE53"
  heatmap-0: "#FFFFFF"
  heatmap-1: "#FAF3DC"
  heatmap-2: "#F6E7B8"
  heatmap-3: "#D8A22E"
  heatmap-4: "#B8860B"
  light:
    primary: "#785600"
    on-primary: "#FFFFFF"
    primary-container: "#986D00"
    on-primary-container: "#FFFBFF"
    secondary: "#725B2E"
    on-secondary: "#FFFFFF"
    secondary-container: "#FCDBA3"
    on-secondary-container: "#775F32"
    tertiary: "#085EA2"
    on-tertiary: "#FFFFFF"
    tertiary-container: "#3477BC"
    on-tertiary-container: "#FDFCFF"
    error: "#B02D29"
    on-error: "#FFFFFF"
    error-container: "#FFDAD6"
    on-error-container: "#8E1214"
    background: "#FFF8F2"
    on-background: "#1E1B17"
    surface: "#FFF8F2"
    surface-dim: "#E0D9D2"
    surface-bright: "#FFF8F2"
    surface-container-lowest: "#FFFFFF"
    surface-container-low: "#FAF2EB"
    surface-container: "#F4EDE6"
    surface-container-high: "#EEE7E0"
    surface-container-highest: "#E8E1DB"
    on-surface: "#1E1B17"
    surface-variant: "#F0E0CA"
    on-surface-variant: "#4F4535"
    outline: "#817563"
    outline-variant: "#D3C4AF"
    inverse-surface: "#33302C"
    inverse-on-surface: "#F7EFE9"
    inverse-primary: "#F7BD48"
    shadow: "#000000"
    scrim: "#000000"
    success: "#0B6D36"
    on-success: "#FFFFFF"
    success-container: "#9EF6B0"
    on-success-container: "#00210B"
  dark:
    primary: "#F7BD48"
    on-primary: "#412D00"
    primary-container: "#BA880F"
    on-primary-container: "#362500"
    secondary: "#E2C28C"
    on-secondary: "#402D04"
    secondary-container: "#5B461B"
    on-secondary-container: "#D3B47F"
    tertiary: "#A1C9FF"
    on-tertiary: "#00325A"
    tertiary-container: "#5594DB"
    on-tertiary-container: "#00294C"
    error: "#FFB4AC"
    on-error: "#690007"
    error-container: "#8E1214"
    on-error-container: "#FFDAD6"
    background: "#15130F"
    on-background: "#E8E1DB"
    surface: "#15130F"
    surface-dim: "#15130F"
    surface-bright: "#3C3934"
    surface-container-lowest: "#100E0A"
    surface-container-low: "#1E1B17"
    surface-container: "#221F1B"
    surface-container-high: "#2D2A25"
    surface-container-highest: "#383430"
    on-surface: "#E8E1DB"
    surface-variant: "#4F4535"
    on-surface-variant: "#D3C4AF"
    outline: "#9C8F7B"
    outline-variant: "#4F4535"
    inverse-surface: "#E8E1DB"
    inverse-on-surface: "#33302C"
    inverse-primary: "#7B5800"
    shadow: "#000000"
    scrim: "#000000"
    success: "#82D996"
    on-success: "#003918"
    success-container: "#005226"
    on-success-container: "#9EF6B0"
```

## Typography

A three-family technical pairing gives every layer of the interface clear hierarchy: **Afacad Flux** brings geometric precision to rank badges and page headings, **Instrument Sans** keeps forms, tables, and requirement copy crisp at small sizes, and **Source Code Pro** renders XP counters, dates (`YYYY-MM-DD`), and problem counts with tabular alignment.

```yaml
typography:
  display-lg:
    fontFamily: "Afacad Flux"
    fontSize: 36px
    fontWeight: 700
    lineHeight: 40px
    letterSpacing: -0.5px
  display-lg-mobile:
    fontFamily: "Afacad Flux"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 32px
    letterSpacing: -0.25px
  headline-lg:
    fontFamily: "Afacad Flux"
    fontSize: 24px
    fontWeight: 700
    lineHeight: 30px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "Afacad Flux"
    fontSize: 20px
    fontWeight: 600
    lineHeight: 26px
    letterSpacing: -0.1px
  title-md:
    fontFamily: "Instrument Sans"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 22px
    letterSpacing: 0px
  body-md:
    fontFamily: "Instrument Sans"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 21px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Instrument Sans"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 18px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Instrument Sans"
    fontSize: 13px
    fontWeight: 600
    lineHeight: 18px
    letterSpacing: 0.1px
  label-sm:
    fontFamily: "Instrument Sans"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 14px
    letterSpacing: 0.3px
  mono-lg:
    fontFamily: "Source Code Pro"
    fontSize: 20px
    fontWeight: 700
    lineHeight: 26px
    letterSpacing: -0.2px
  mono-sm:
    fontFamily: "Source Code Pro"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0px
```

## Layout & Spacing

The workspace uses a **Centered Max-Width Grid** (`1080px` max width on desktop with `20px` horizontal margins, tightening to `12px` below `680px`). An `8px` base unit (with a `4px` half-step for compact pills and heatmap cells) governs all internal padding and section rhythm.

- **Dashboard Priority:** The Rank Hero card always anchors the top of `<main>`, followed by a 3-column auto-fit summary grid (`minmax(220px, 1fr)`) and the 12-week Activity Heatmap (`7` rows × `12` columns).
- **Responsive Reflow:** Skill Tree cards (`minmax(210px, 1fr)`), Badge cards (`minmax(230px, 1fr)`), and Next-Rank requirement tiles (`minmax(180px, 1fr)`) reflow automatically without horizontal scroll.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 12px
  gutter-lg: 16px
  gutter-xl: 24px
  section: 20px
  page-margin: 20px
```

## Elevation & Depth

Hierarchy relies on **Tonal Layering + Crisp Borders + Tactile Hover Lift**. Resting cards sit on `surface-container-lowest` (`#FFFFFF`) or `surface-container-low` (`#FAF2EB`) with a `1px` `outline-variant` (`#D3C4AF`) border and zero heavy drop shadows. Interactive cards (Skill Tree nodes, Badge cards, Boss rows, and primary action tiles) gain a subtle warm-tinted border shift (`gold` / `primary`) and a `1px` upward lift with a whisper-soft ambient shadow (`0 4px 12px rgba(30, 27, 23, 0.06)`) on hover or focus-visible.

## Shapes

A restrained, structured corner system keeps the interface feeling like an engineering notebook: `6px` (`sm`) for inputs, buttons, and heatmap cells; `8px` (`DEFAULT`) for standard cards and requirement tiles; `12px` (`md`) for hero containers and interactive drawers; and `9999px` (`full`) for topic pills, difficulty badges, and status chips.

```yaml
rounded:
  sm: 6px
  DEFAULT: 8px
  md: 12px
  lg: 16px
  full: 9999px
```

## Motion & Micro-interaction

Motion transforms the interface from static to responsive while preserving calm focus. Every interactive control gives immediate tactile confirmation (`120ms` hover/press feedback), progress bars and XP meters animate smoothly on load or update (`320ms`), and contextual inspection drawers or tooltips enter with a crisp deceleration curve. All motion honours `prefers-reduced-motion` and animates only `transform`, `opacity`, and `border-color`/`background-color`.

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  progress-fill:
    duration: 320ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-enter:
    duration: 200ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-exit:
    duration: 140ms
    delay: 0ms
    timingFunction: cubic-bezier(0.3, 0, 1, 1)
```

## Voice & Content Strategy

- **Tone:** Direct, calm, and encouraging—never loud or patronizing. Status updates confirm what changed (`"Logged Two Sum · +35 XP toward Rank B"`) rather than celebrating with exclamation storms.
- **Capitalisation:** Title Case for navigation items (`Dashboard`, `Log Solve`, `Skill Tree`) and Rank/Badge names (`Rank A`, `Foundation Stone`); Sentence case for requirement hints, form labels, and empty states.
- **Terminology:** Always use *Solve*, *XP*, *Streak*, *Freeze*, *Boss Rematch*, and *Skill Tree* consistently.
- **Actionable Locked & Empty States:** Locked items always state the exact missing requirement (`"Needs 2 more Medium no-hint solves in Graphs"`). Empty tables show a single calm line with a direct next action.
- **Numbers & Dates:** Dates use ISO `YYYY-MM-DD` in monospace; XP, streaks, and problem counts use tabular numerals.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Table** → `@components/table.html` — `table-standard`, `table-interactive`, `table-selectable`
- **Typography** → `@components/typography.html` — `typography-display`, `typography-body`, `typography-label`
