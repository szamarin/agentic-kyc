#let paystub(
  company-name: "Acme Corp",
  company-address: "123 Business Rd, City, State 12345",
  employee-name: "John Doe",
  employee-address: "456 Home St, City, State 12345",
  employee-id: "EMP-001",
  pay-period: "01/01/2023 - 01/15/2023",
  pay-date: "01/20/2023",
  earnings: (), // array of dicts: (desc: "Regular", hours: 80, rate: 25.0, current: 2000.0, ytd: 4000.0)
  deductions: (), // array of dicts: (desc: "Federal Tax", current: 200.0, ytd: 400.0)
  ytd-gross: 0.0,
  ytd-net: 0.0,
  current-gross: 0.0,
  current-net: 0.0,
  body
) = {
  set page(paper: "us-letter", margin: (x: 1in, y: 1in))
  set text(font: "Helvetica", size: 10pt)
  
  // Header
  align(center)[
    #text(size: 16pt, weight: "bold")[EARNINGS STATEMENT]
  ]
  
  v(1em)
  
  // Company & Employee Info
  grid(
    columns: (1fr, 1fr),
    gutter: 2em,
    [
      *Company Information* 
      #company-name 
      #company-address
    ],
    [
      *Employee Information* 
      #employee-name 
      #employee-address 
      ID: #employee-id
    ]
  )
  
  v(1.5em)
  
  // Pay Period Info
  table(
    columns: (1fr, 1fr),
    stroke: 0.5pt,
    fill: (x, y) => if y == 0 { luma(230) } else { none },
    [*Pay Period*], [*Pay Date*],
    pay-period, pay-date
  )
  
  v(1.5em)
  
  // Earnings and Deductions Tables
  grid(
    columns: (55%, 40%),
    gutter: 5%,
    [
      *Earnings*
      #table(
        columns: (2fr, 1fr, 1fr, 1.2fr, 1.2fr),
        stroke: 0.5pt,
        fill: (x, y) => if y == 0 { luma(230) } else { none },
        [*Description*], [*Hours*], [*Rate*], [*Current*], [*YTD*],
        ..earnings.map(e => (
          e.desc,
          str(e.at("hours", default: "-")),
          if "rate" in e [ \$#str(e.rate) ] else [ - ],
          [\$#str(e.current)],
          [\$#str(e.ytd)]
        )).flatten()
      )
    ],
    [
      *Deductions*
      #table(
        columns: (2fr, 1fr, 1fr),
        stroke: 0.5pt,
        fill: (x, y) => if y == 0 { luma(230) } else { none },
        [*Description*], [*Current*], [*YTD*],
        ..deductions.map(d => (
          d.desc,
          [\$#str(d.current)],
          [\$#str(d.ytd)]
        )).flatten()
      )
    ]
  )
  
  v(2em)
  
  // Summary Table
  table(
    columns: (1fr, 1fr, 1fr, 1fr),
    stroke: 0.5pt,
    fill: (x, y) => if y == 0 { luma(230) } else { none },
    [*Current Gross*], [*YTD Gross*], [*Current Net Pay*], [*YTD Net Pay*],
    [\$#str(current-gross)], [\$#str(ytd-gross)], [\$#str(current-net)], [\$#str(ytd-net)]
  )
  
  body
}

