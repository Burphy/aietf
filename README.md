# 畢氏定理 (Pythagorean Theorem)

## 公式

$$a^2 + b^2 = c^2$$

其中 `a`、`b` 為直角三角形的兩股，`c` 為斜邊。

---

## Python 程式碼

### 產生畢氏三元組

```python
def find_pythagorean_triples(limit=100, count=10):
    triples = []
    for a in range(1, limit):
        for b in range(a, limit):
            c_squared = a**2 + b**2
            c = int(c_squared**0.5)
            if c * c == c_squared:
                triples.append((a, b, c))
                if len(triples) >= count:
                    return triples
    return triples

triples = find_pythagorean_triples(limit=100, count=10)

print(f"{'a':>5} {'b':>5} {'c':>5}   驗證")
print("-" * 40)
for a, b, c in triples:
    print(f"{a:>5} {b:>5} {c:>5}   {a}² + {b}² = {c}²  ({a**2} + {b**2} = {c**2})")
```

### 驗證指定三元組

```python
def verify_pythagorean(a, b, c):
    return a**2 + b**2 == c**2

a, b, c = 10, 24, 26
result = verify_pythagorean(a, b, c)

print(f"{a}² + {b}² = {c}²")
print(f"{a**2} + {b**2} = {c**2}")
print(f"{a**2 + b**2} = {c**2}")
print(f"結果：{'✓ 符合畢氏定理' if result else '✗ 不符合畢氏定理'}")
```

---

## 範例輸出

```
    a     b     c   驗證
----------------------------------------
    3     4     5   3² + 4² = 5²  (9 + 16 = 25)
    5    12    13   5² + 12² = 13²  (25 + 144 = 169)
    6     8    10   6² + 8² = 10²  (36 + 64 = 100)
    7    24    25   7² + 24² = 25²  (49 + 576 = 625)
    8    15    17   8² + 15² = 17²  (64 + 225 = 289)
    9    12    15   9² + 12² = 15²  (81 + 144 = 225)
    9    40    41   9² + 40² = 41²  (81 + 1600 = 1681)
   10    24    26   10² + 24² = 26²  (100 + 576 = 676)
   11    60    61   11² + 60² = 61²  (121 + 3600 = 3721)
   12    16    20   12² + 16² = 20²  (144 + 256 = 400)
```
