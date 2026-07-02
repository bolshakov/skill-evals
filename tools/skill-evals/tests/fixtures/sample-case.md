---
skill: documentation
mode: review
samples: 4
---
## Scenario
```diff
+	// increment i
 	i++
```

## Must flag
- The "// increment i" comment restates the code.

## Must not flag
- The `i++` line.
