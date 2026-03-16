#let w2-form(
  year: "2023",
  ein: "12-3456789",
  employer-name: "Acme Corp",
  employer-address: "123 Business Rd, City, State 12345",
  ssn: "XXX-XX-XXXX",
  employee-name: "John Doe",
  employee-address: "456 Home St, City, State 12345",
  wages: 0.0,
  fed-tax: 0.0,
  ss-wages: 0.0,
  ss-tax: 0.0,
  med-wages: 0.0,
  med-tax: 0.0,
  ss-tips: 0.0,
  allocated-tips: 0.0,
  dep-care: 0.0,
  state: "ST",
  state-id: "98765432",
  state-wages: 0.0,
  state-tax: 0.0,
  local-wages: 0.0,
  local-tax: 0.0,
  locality: "",
  body
) = {
  set page(paper: "us-letter", margin: (x: 0.5in, y: 0.5in))
  set text(font: "Helvetica", size: 9pt)
  
  // Header
  grid(
    columns: (1fr, 1fr),
    [ #text(size: 14pt, weight: "bold")[Form W-2] ],
    [ #align(right)[ #text(size: 12pt)[Wage and Tax Statement #year] ] ]
  )
  
  v(0.5em)
  
  table(
    columns: (3fr, 2fr, 2fr),
    stroke: 1pt,
    
    // Row 1
    table.cell(rowspan: 2)[
      *a Employee's social security number* 
      #ssn
    ],
    [*1 Wages, tips, other comp.* \ #wages],
    [*2 Federal income tax withheld* \ #fed-tax],
    
    // Row 2
    [*3 Social security wages* \ #ss-wages],
    [*4 Social security tax withheld* \ #ss-tax],
    
    // Row 3
    table.cell(rowspan: 2)[
      *b Employer identification number (EIN)* 
      #ein
    ],
    [*5 Medicare wages and tips* \ #med-wages],
    [*6 Medicare tax withheld* \ #med-tax],
    
    // Row 4
    [*7 Social security tips* \ #ss-tips],
    [*8 Allocated tips* \ #allocated-tips],
    
    // Row 5
    table.cell(rowspan: 2)[
      *c Employer's name, address, and ZIP code* 
      #employer-name 
      #employer-address
    ],
    [*9* \ ],
    [*10 Dependent care benefits* \ #dep-care],
    
    // Row 6
    [*11 Nonqualified plans* \ ],
    [*12a* \ ],
    
    // Row 7
    table.cell(rowspan: 2)[
      *e Employee's first name and initial* 
      #employee-name 
      
      *f Employee's address and ZIP code* 
      #employee-address
    ],
    [*13 Statutory employee / Retirement plan / Third-party sick pay* \ ],
    [*12b* \ ],
    
    // Row 8
    [*14 Other* \ ],
    [*12c* \ ],
    
    // Row 9
    [*15 State* | *Employer's state ID number* 
      #state | #state-id
    ],
    [*16 State wages, tips, etc.* \ #state-wages],
    [*17 State income tax* \ #state-tax],
    
    // Row 10
    [*18 Local wages, tips, etc.* \ #local-wages],
    [*19 Local income tax* \ #local-tax],
    [*20 Locality name* \ #locality]
  )
  
  v(1em)
  
  align(center)[
    #text(size: 8pt)[Copy B - To Be Filed With Employee's FEDERAL Tax Return. This information is being furnished to the Internal Revenue Service.]
  ]
  
  body
}

