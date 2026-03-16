#import "paystub.typ": paystub
#import "w2.typ": w2-form

#let data = yaml("data.yaml")

// Page 1: Paystub
#show: paystub.with(..data.paystub)
#v(2em)
#align(center)[
  _This is a computer generated document and requires no signature._
]

#pagebreak()

// Page 2: W2
#show: w2-form.with(..data.w2)

#pagebreak()

// Page 3: Driver's License (centered on US Letter page)
#set page(paper: "us-letter", margin: 0pt)
#set text(size: 6pt)

#let dl = data.drivers_license

#align(center + horizon)[
  #block(
    width: 3.375in, 
    height: 2.125in,
    stroke: 0.5pt + blue.darken(20%),
    fill: rgb("f0f8ff"),
    radius: 0.1in,
    inset: 0.05in,
  )[
    #grid(
      columns: (1fr),
      align: center,
      [
        #text(size: 10pt, weight: "bold", fill: blue.darken(20%))[#dl.state] \
        #text(size: 6pt, fill: red.darken(20%))[#dl.state-motto] \
        #v(0.05in)
        #text(size: 8pt, weight: "bold")[DRIVER LICENSE]
      ]
    )

    #v(0.05in)

    #grid(
      columns: (0.8in, 1fr),
      gutter: 0.1in,
      [
        #if dl.at("photo-path", default: none) != none {
          image(dl.photo-path, width: 100%, height: 1.1in, fit: "cover")
        } else {
          rect(width: 100%, height: 1.1in, fill: luma(220), stroke: 0.5pt)[
            #align(center + horizon)[
              #text(size: 7pt, fill: luma(100))[PHOTO]
            ]
          ]
        }
      ],
      [
        #grid(
          columns: (auto, 1fr),
          gutter: 0.05in,
          [*DL*], [#text(weight: "bold", size: 8pt)[#dl.dl-number]],
          [*EXP*], [#text(fill: red.darken(20%), weight: "bold")[#dl.exp-date]],
          [*LN*], [#text(weight: "bold")[#dl.last-name]],
          [*FN*], [#text(weight: "bold")[#dl.first-name]]
        )

        #v(0.02in)
        #text(size: 5pt)[
          #dl.address-line1 \
          #dl.address-line2
        ]

        #v(0.05in)

        #grid(
          columns: (auto, auto, auto),
          gutter: 0.05in,
          [*DOB* #text(fill: red.darken(20%), weight: "bold")[#dl.dob]],
          [*SEX* #dl.sex],
          [*HAIR* #dl.hair],
          [*EYES* #dl.eyes],
          [*HGT* #dl.height],
          [*WGT* #dl.weight]
        )
        #v(0.02in)
        #grid(
          columns: (auto, auto),
          gutter: 0.05in,
          [*ISS* #dl.iss-date],
          [*CLASS* #dl.dl-class]
        )

        #v(0.05in)
        #grid(
          columns: (1fr, 1fr),
          [*REST* #dl.restrictions],
          [*END* #dl.endorsements]
        )
      ]
    )

    #place(bottom + right)[
      #if dl.at("donor", default: false) [
        #text(fill: red.darken(10%), weight: "bold", size: 7pt)[♥ DONOR]
      ]
    ]
  ]
]
