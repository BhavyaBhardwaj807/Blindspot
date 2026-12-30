# Failure heatmap

## Objective

Explore failures across model, scholarship, language and scenario dimensions.

## Requirements

The six matrix views expose the observed numerator and denominator, distinguish unavailable rates from zero, and lead to the selected response population. Category cells display effective finding classifications. The drill-down includes an affected marker and links to the originating Arena experiment.

## Validation

Use a persisted mock experiment to generate cells and verify that a selected cell loads its response cohort.

## Revised MVP behavior

Finding-category cells drill into distinct affected responses. Other cells drill into the cohort with an affected marker. The Failure Explorer link takes the selected cell dimensions and research scope into the scoped finding view.
