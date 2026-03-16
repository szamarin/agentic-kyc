#let drivers-license(
  state: "CALIFORNIA",
  state-motto: "USA",
  dl-class: "C",
  dl-number: "A1234567",
  exp-date: "12/31/2028",
  last-name: "DOE",
  first-name: "JOHN",
  address-line1: "123 MAIN STREET",
  address-line2: "ANYTOWN, CA 90210",
  dob: "01/01/1980",
  sex: "M",
  hair: "BRN",
  eyes: "BLU",
  height: "5'-10\"",
  weight: "180 lb",
  iss-date: "01/15/2023",
  restrictions: "NONE",
  endorsements: "NONE",
  donor: true,
  photo-path: none,
  body
) = {
  // Set up a compact page size similar to an ID card (approx 3.375" x 2.125")
  set page(width: 3.375in, height: 2.125in, margin: 0.1in)
  set text(font: "Comic Neue", size: 6pt)

  // Outer container
  block(
    width: 100%, height: 100%,
    stroke: 0.5pt + blue.darken(20%),
    fill: rgb("f0f8ff"), // Alice blue background
    radius: 0.1in,
    inset: 0.05in,
    [
      // Header
      #grid(
        columns: (1fr),
        align: center,
        [
          #text(size: 10pt, weight: "bold", fill: blue.darken(20%))[#state] \
          #text(size: 6pt, fill: red.darken(20%))[#state-motto] \
          #v(0.05in)
          #text(size: 8pt, weight: "bold")[DRIVER LICENSE]
        ]
      )

      #v(0.05in)

      // Main Body Grid: Photo (left) | Info (right)
      #grid(
        columns: (0.8in, 1fr),
        gutter: 0.1in,
        // Photo Placeholder or Actual Image
        [
          #if photo-path != none {
            image(photo-path, width: 100%, height: 1.1in, fit: "cover")
          } else {
            rect(width: 100%, height: 1.1in, fill: luma(220), stroke: 0.5pt)[
              #align(center + horizon)[
                #text(size: 7pt, fill: luma(100))[PHOTO]
              ]
            ]
          }
        ],
        // Information block
        [
          #grid(
            columns: (auto, 1fr),
            gutter: 0.05in,
            [*DL*], [#text(weight: "bold", size: 8pt)[#dl-number]],
            [*EXP*], [#text(fill: red.darken(20%), weight: "bold")[#exp-date]],
            [*LN*], [#text(weight: "bold")[#last-name]],
            [*FN*], [#text(weight: "bold")[#first-name]]
          )

          #v(0.02in)
          #text(size: 5pt)[
            #address-line1 \
            #address-line2
          ]

          #v(0.05in)

          // Physical Attributes
          #grid(
            columns: (auto, auto, auto),
            gutter: 0.05in,
            [*DOB* #text(fill: red.darken(20%), weight: "bold")[#dob]],
            [*SEX* #sex],
            [*HAIR* #hair],
            [*EYES* #eyes],
            [*HGT* #height],
            [*WGT* #weight]
          )
          #v(0.02in)
          #grid(
            columns: (auto, auto),
            gutter: 0.05in,
            [*ISS* #iss-date],
            [*CLASS* #dl-class]
          )

          #v(0.05in)
          #grid(
            columns: (1fr, 1fr),
            [*REST* #restrictions],
            [*END* #endorsements]
          )
        ]
      )

      // Footer
      #place(bottom + right)[
        #if donor [
          #text(fill: red.darken(10%), weight: "bold", size: 7pt)[♥ DONOR]
        ]
      ]

      #body
    ]
  )
}

