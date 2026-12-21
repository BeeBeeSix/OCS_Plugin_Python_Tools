unfold_dialog : dialog {
  label = "3D Solid to Paper Model Unfolder (FBX / OBJ)";

  : boxed_column {
    label = "Source Mesh & Scale";

    : edit_box {
      key = "mesh_file";
      label = "FBX / OBJ Filename (in drawing folder):";
      edit_width = 28;
    }

    : edit_box {
      key = "scale_factor";
      label = "Unfold Scale Multiplier (1.0 = 1:1):";
      edit_width = 12;
    }
  }

  : boxed_column {
    label = "Glue Tabs & Fold Formatting";

    : edit_box {
      key = "tab_width";
      label = "Glue Tab Width (drawing units):";
      edit_width = 12;
    }

    : edit_box {
      key = "flat_angle";
      label = "Coplanar Merge Angle (deg, e.g. 1.0):";
      edit_width = 12;
    }

    : toggle {
      key = "add_tabs";
      label = "Generate trapezoidal glue tabs on cut edges";
      value = "1";
    }

    : toggle {
      key = "add_labels";
      label = "Add matching edge pair numbers";
      value = "1";
    }
  }

  ok_cancel;
}
