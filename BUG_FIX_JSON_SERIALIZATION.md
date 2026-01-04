# Bug Fix: JSON Serialization Error

## Date
2026-01-04

## Issue
When running the system with `python3 src/main.py --image <path>`, the following error occurred:

```
TypeError: Object of type int64 is not JSON serializable
```

## Root Cause
NumPy data types (np.int64, np.float64, etc.) are not directly serializable to JSON. When the system attempted to save results to JSON format, it failed because the detection results contained NumPy scalar types.

## Solution
Added a recursive conversion function `convert_to_serializable()` in `src/main.py` (line 368-383) that:

1. Recursively traverses dictionaries, lists, and tuples
2. Converts NumPy integers (np.int64, np.int32) to Python int
3. Converts NumPy floats (np.float64, np.float32) to Python float
4. Converts NumPy arrays to Python lists
5. Preserves all other data types

## Code Changes

**File:** `src/main.py`
**Function:** `BallLocalizationPipeline.save_results()`

```python
def convert_to_serializable(obj):
    """Convert NumPy types to Python native types."""
    if isinstance(obj, dict):
        return {k: convert_to_serializable(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_to_serializable(item) for item in obj]
    elif isinstance(obj, tuple):
        return tuple(convert_to_serializable(item) for item in obj)
    elif isinstance(obj, (np.integer, np.int64, np.int32)):
        return int(obj)
    elif isinstance(obj, (np.floating, np.float64, np.float32)):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    else:
        return obj

serializable_result = convert_to_serializable(result)
```

## Testing
After the fix:
- ✅ Single image processing works correctly
- ✅ JSON output is properly formatted
- ✅ Batch processing works for multiple images
- ✅ All numeric values are correctly preserved
- ✅ Visualization files are generated successfully

## Example Output
```json
{
  "image_name": "red_10.jpg",
  "detections": [
    {
      "color": "red",
      "color_confidence": 0.9996689655172414,
      "depth_mm": 174.26761932946943,
      "position_3d": [34.49412386262328, 33.26742127210138, 174.26761932946943]
    }
  ]
}
```

## Status
✅ **RESOLVED** - System now properly saves all results to JSON format.
