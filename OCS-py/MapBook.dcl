mapbook_dialog : dialog {
  label = "MapBook Settings";

  : boxed_column {
    label = "Map Extent (Select a Boundary Rectangle or Enter Limits)";
    : row {
      : edit_box { key = "min_x"; label = "Min X (West):"; value = "0.0"; edit_width = 14; }
      : edit_box { key = "min_y"; label = "Min Y (South):"; value = "0.0"; edit_width = 14; }
    }
    : row {
      : edit_box { key = "max_x"; label = "Max X (East):"; value = "0.0"; edit_width = 14; }
      : edit_box { key = "max_y"; label = "Max Y (North):"; value = "0.0"; edit_width = 14; }
    }
  }

  : boxed_column {
    label = "Scale, Overlap & Viewport Frame (mm)";
    : row {
      : edit_box { key = "scale"; label = "Viewport Scale (1 : N):"; value = "2500"; edit_width = 12; }
      : edit_box { key = "overlap"; label = "Overlap (%):"; value = "10"; edit_width = 8; }
    }
    : row {
      : edit_box { key = "vp_w"; label = "Viewport Width (mm):"; value = "396.0"; edit_width = 10; }
      : edit_box { key = "vp_h"; label = "Viewport Height (mm):"; value = "243.0"; edit_width = 10; }
    }
    : row {
      : edit_box { key = "vp_cx"; label = "VP Center X (mm):"; value = "215.0"; edit_width = 10; }
      : edit_box { key = "vp_cy"; label = "VP Center Y (mm):"; value = "168.5"; edit_width = 10; }
    }
  }

  : boxed_column {
    label = "Template Settings";
    : row {
      : edit_box { key = "tpl_file"; label = "Template DWG:"; value = "F:\\GIS-DATA\\A3L-MAPBOOK.dwg"; edit_width = 28; }
      : button { key = "browse_tpl"; label = "Browse..."; }
    }
    : toggle { key = "clear_old"; label = "Clear old Rxx-Cxx layouts"; value = "1"; }
  }

  ok_cancel;
}
