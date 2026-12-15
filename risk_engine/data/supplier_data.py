
# Sample Supplier Profiles

suppliers = [

    # Supplier 1 - Low Risk
    {
        "supplier_data": {
            "name": "ABC Technologies",
            "gst_number": "29ABCDE1234F1Z5"
        },

        "documents": {
            "iso_certificate": True,
            "gst_certificate": True,
            "business_license": True
        },

        "assessment": {
            "quality_complaints": 0,
            "delivery_performance": "good",
            "financial_stability": "strong"
        }
    },

    # Supplier 2 - Medium Risk
    {
        "supplier_data": {
            "name": "Global Industries",
            "gst_number": "29FGHIJ5678K1Z5"
        },

        "documents": {
            "iso_certificate": True,
            "gst_certificate": True,
            "business_license": True
        },

        "assessment": {
            "quality_complaints": 2,
            "delivery_performance": "poor",
            "financial_stability": "stable"
        }
    },

    # Supplier 3 - High Risk
    {
        "supplier_data": {
            "name": "Star Enterprises",
            "gst_number": "29KLMNO1234P1Z5"
        },

        "documents": {
            "iso_certificate": False,
            "gst_certificate": True,
            "business_license": False
        },

        "assessment": {
            "quality_complaints": 4,
            "delivery_performance": "poor",
            "financial_stability": "weak"
        }
    },

    # Supplier 4 - Low Risk
    {
        "supplier_data": {
            "name": "Prime Solutions",
            "gst_number": "29PQRST5678U1Z5"
        },

        "documents": {
            "iso_certificate": True,
            "gst_certificate": True,
            "business_license": True
        },

        "assessment": {
            "quality_complaints": 0,
            "delivery_performance": "good",
            "financial_stability": "stable"
        }
    },

    # Supplier 5 - High Risk
    {
        "supplier_data": {
            "name": "Modern Suppliers",
            "gst_number": "29UVWXY1234Z1Z5"
        },

        "documents": {
            "iso_certificate": True,
            "gst_certificate": False,
            "business_license": True
        },

        "assessment": {
            "quality_complaints": 5,
            "delivery_performance": "poor",
            "financial_stability": "weak"
        }
    }

]
