(defun _ocs-dcl-path (filename / base)
  (setq base (if (and *ocs-py-dir* (/= *ocs-py-dir* ""))
               *ocs-py-dir*
               (strcat (getenv "APPDATA") "/OpenCADStudio/pluginslocal/my.ocs.tools/OCS-py")
             )
  )
  (strcat base "/" filename)
)

(defun _set-unfold-cfg-xdata (mfile scl tabw flatang tabs lbls / ss ent edata xdata)
  (regapp "OCS_PY_CFG")
  (setq ss (ssget "_X" '((0 . "POINT") (8 . "OCS-PY-CFG-UNFOLD"))))
  (if ss
    (entdel (ssname ss 0))
  )
  (entmake '((0 . "POINT") (8 . "OCS-PY-CFG-UNFOLD") (10 0.0 0.0 0.0)))
  (setq ent (entlast))
  (setq edata (entget ent))
  (setq xdata
    (list
      (list -3
        (list "OCS_PY_CFG"
          (cons 1000 "tool=UNFOLD")
          (cons 1000 (strcat "file=" mfile))
          (cons 1000 (strcat "scale=" scl))
          (cons 1000 (strcat "tab_width=" tabw))
          (cons 1000 (strcat "flat_angle=" flatang))
          (cons 1000 (strcat "tabs=" tabs))
          (cons 1000 (strcat "labels=" lbls))
        )
      )
    )
  )
  (entmod (append edata xdata))
)

(defun c:UNFOLDDLG ( / dcl_id status mfile scl tabw flatang tabs lbls )
  (setq dcl_id (load_dialog (_ocs-dcl-path "unfold.dcl")))
  (if (not (new_dialog "unfold_dialog" dcl_id))
    (progn
      (princ "\nError: Could not load unfold.dcl")
      (exit)
    )
  )

  (setq mfile   "model.fbx"
        scl     "1.0"
        tabw    "5.0"
        flatang "1.0"
        tabs    "1"
        lbls    "1"
  )

  (set_tile "mesh_file"    mfile)
  (set_tile "scale_factor" scl)
  (set_tile "tab_width"    tabw)
  (set_tile "flat_angle"   flatang)
  (set_tile "add_tabs"     tabs)
  (set_tile "add_labels"   lbls)

  (action_tile "accept"
    "(setq mfile   (get_tile \"mesh_file\")
           scl     (get_tile \"scale_factor\")
           tabw    (get_tile \"tab_width\")
           flatang (get_tile \"flat_angle\")
           tabs    (get_tile \"add_tabs\")
           lbls    (get_tile \"add_labels\"))
     (done_dialog 1)"
  )
  (action_tile "cancel" "(done_dialog 0)")

  (setq status (start_dialog))
  (unload_dialog dcl_id)

  (if (= status 1)
    (progn
      (_set-unfold-cfg-xdata mfile scl tabw flatang tabs lbls)
      (princ (strcat "\nSaved Paper Unfolder settings (File=" mfile ", TabWidth=" tabw ")."))
    )
    (princ "\nDialog cancelled.")
  )
  (princ)
)
