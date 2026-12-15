txtcurve_dialog : dialog {
  label = "Text Along Curve / Spline";

  : boxed_column {
    label = "Text Settings";

    : edit_box {
      key = "txt_str";
      label = "Text String:";
      value = "TEXT ALONG SPLINE TEXT ALONG SPLINE TEXT ALONG SPLINE TEXT ALONG SPLINE TEXT ALONG SPLINE TEXT ALONG SPLINE TEXT ALONG SPLINE TEXT ALONG SPLINE TEXT ALONG SPLINE TEXT ALONG SPLINE TEXT ALONG SPLINE TEXT ALONG SPLINE ";
      edit_width = 50;
      edit_limit = 512;
      multiline = true;
      height = 4;
    }

    : edit_box {
      key = "txt_height";
      label = "Text Height:";
      value = "2.5";
      edit_width = 12;
    }

    : edit_box {
      key = "char_spacing";
      label = "Spacing Factor (1.0 = normal):";
      value = "1.0";
      edit_width = 12;
    }

    : edit_box {
      key = "offset_dist";
      label = "Offset from Curve (+ above / - below):";
      value = "0.5";
      edit_width = 12;
    }

    : edit_box {
      key = "layer_name";
      label = "Target Layer:";
      value = "CURVE-TEXT";
      edit_width = 18;
    }

    : toggle {
      key = "reverse_dir";
      label = "Reverse direction along curve";
      value = "0";
    }
  }

  ok_cancel;
}
