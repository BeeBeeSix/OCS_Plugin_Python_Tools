area_dialog : dialog {
  label = "Polyline Area Labeler";

  : boxed_column {
    label = "Label Settings";

    : edit_box {
      key = "prefix_txt";
      label = "Prefix Text:";
      value = "";
      edit_width = 18;
    }

    : edit_box {
      key = "txt_height";
      label = "Text Height:";
      value = "2.5";
      edit_width = 12;
    }

    : popup_list {
      key = "decimals";
      label = "Decimal Places:";
      list = "0\n1\n2\n3\n4";
      value = "2";
      edit_width = 12;
    }

    : popup_list {
      key = "units";
      label = "Units:";
      list = "m2 (Square Meters)\nha (Hectares)\nsq.m\nNone";
      value = "0";
      edit_width = 18;
    }

    : edit_box {
      key = "layer_name";
      label = "Target Layer:";
      value = "AREA-FIELDS";
      edit_width = 18;
    }

    : toggle {
      key = "clear_old";
      label = "Clear existing labels on layer";
      value = "1";
    }
  }

  ok_cancel;
}
