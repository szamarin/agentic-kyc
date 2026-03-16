#import "w2.typ": w2-form
#let data = yaml("data.yaml").w2
#show: w2-form.with(..data)
