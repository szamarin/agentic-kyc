enum DocumentType {
  W2Form
  PayStub
  DriverLicense
  Unknown
}

function ClassifyDocument(document: image) -> DocumentType {
  client "BedrockNova2Lite"
  prompt #"
    Classify the following document into one of the following types: W2Form, PayStub, DriverLicense.
    If the document does not match any of these types, classify it as Unknown.

    Document:
    {{ document }}

    {{ ctx.output_format }}
  "#
}

class Date {
  year int
  month int
  day int
}

class W2Form {
  employer_name string
  employee_name string
  employer_address string
  wages float
  federal_tax_withheld float
  social_security_wages float
  social_security_tax_withheld float
  medicare_wages float
  medicare_tax_withheld float

}

class PayStub {
  pay_period string
  pay_date Date
  employer_name string
  employee_name string
  wages float
  tax_withheld float
}

class DriverLicense {
  license_number string
  name string
  date_of_birth Date
  expiration_date Date
}


function ExtractDocumentInfo(document: image, document_type: DocumentType) -> W2Form | PayStub | DriverLicense {
  client "BedrockNova2Lite"
  prompt #"
    Extract relevant information from the following document based on its type.

    Document Type: {{ document_type }}
    Document:
    {{ document }}

    {{ ctx.output_format }}
  "#
}



// Test the function with a sample resume. Open the VSCode playground to run this.
test classify_document_test {
  functions [ClassifyDocument]
  args {
    document {
      file ../../../typst_templates/sample_documents-page-2.png
    }
  }
}

test extract_driver_licence_test {
  functions [ExtractDocumentInfo]
  args {
    document {
      file ../../../typst_templates/sample_documents-page-3.png
    }
    document_type DriverLicense
  }
}

test extract_w2_form_test {
  functions [ExtractDocumentInfo]
  args {
    document {
      file ../../../typst_templates/sample_documents-page-2.png
    }
    document_type W2Form
  }
}

test extract_pay_stub_test {
  functions [ExtractDocumentInfo]
  args {
    document {
      file ../../../typst_templates/sample_documents-page-1.png
    }
    document_type PayStub
  }
}


test sample_w2_form_test {
  functions [ExtractDocumentInfo]
  args {
    document {
      file "../sample_w2.png"
    }
    document_type W2Form
  }
}
