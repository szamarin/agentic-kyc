#import "paystub.typ": paystub
#let data = yaml("data.yaml").paystub
#show: paystub.with(..data)

#v(2em)
#align(center)[
  _This is a computer generated document and requires no signature._
]
