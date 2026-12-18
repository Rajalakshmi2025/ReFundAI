# \# Failure → Fix: Order ID Extraction

# 

# \## 1. Original limitation

# 

# The initial order ID extraction pattern accepted only IDs containing a hyphen, such as `ORD-1001`.

# 

# When a customer entered an order ID without the hyphen (`ORD1001`), the agent could not extract the ID. This caused the workflow to treat the request as an invalid order ID and escalate it.

# 

# \## 2. Root cause

# 

# The original regular expression was:

# 

# ```python

# ORDER\_ID\_RE = re.compile(r"\\bORD-\\d{4}\\b", re.IGNORECASE)

# ```

# 

# It only recognised the `ORD-1234` format.

# 

# \## 3. Fix implemented

# 

# The regular expression was updated to:

# 

# ```python

# ORDER\_ID\_RE = re.compile(r"\\bORD\[-\\s]?(\\d{4})\\b", re.IGNORECASE)

# ```

# 

# The extraction logic was also updated:

# 

# ```python

# order\_id = f"ORD-{match.group(1)}" if match else None

# ```

# 

# This supports three formats and normalises them into the standard database format.

# 

# \## 4. Verification

# 

# The updated extraction logic was tested with:

# 

# | Customer input | Normalised order ID |

# |---|---|

# | ORD-1001 | ORD-1001 |

# | ORD1001 | ORD-1001 |

# | ORD 1001 | ORD-1001 |

# 

# All three extraction tests passed.

# 

# \### Actual application test

# 

# \*\*Input:\*\*

# 

# `Please refund ORD1001, wrong size`

# 

# \*\*Observed result:\*\*

# 

# \- Extracted order ID: ORD-1001

# \- Decision: APPROVED

# \- Ticket ID: #1

# \- Policy result: Within 30-day window (11 days) and under the amount limit.

# \- Langfuse: ON

# 

# The application successfully processed the request without requiring the customer to enter a hyphen.

# 

# \*Note: The successful after-fix test was reproduced in the application. The original failure is documented from the original regex limitation; a separate before-fix application run was not captured.\*

# 

# \## 5. What I learned

# 

# I learned that small input-format differences can prevent an otherwise valid request from being processed correctly. Normalising user input before database lookup makes the system more robust and improves the customer experience. I also learned the importance of testing edge cases and documenting actual results.

