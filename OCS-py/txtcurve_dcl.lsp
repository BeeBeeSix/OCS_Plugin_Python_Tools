(defun _set-txtcurve-xdata (txt hgt spc off lyr rev / ss ent edata xdata)
  (regapp "OCS_PY_CFG")
  (setq ss (ssget "_X" '((0 . "POINT") (8 . "OCS-PY-CFG-TXTCURVE"))))
  (if ss
    (setq ent (ssname ss 0))
    (progn
      (entmake '((0 . "POINT") (8 . "OCS-PY-CFG-TXTCURVE") (10 0.0 0.0 0.0)))
      (setq ent (entlast))
    )
  )
  (setq edata (entget ent))
  (setq xdata
    (list
      (list -3
        (list "OCS_PY_CFG"
          (cons 1000 "tool=TXTCURVE")
          (cons 1000 (strcat "text=" txt))
          (cons 1000 (strcat "height=" hgt))
          (cons 1000 (strcat "spacing=" spc))
          (cons 1000 (strcat "offset=" off))
          (cons 1000 (strcat "layer=" lyr))
          (cons 1000 (strcat "reverse=" rev))
        )
      )
    )
  )
  (entmod (append edata xdata))
)


(defun _ocs-dcl-path (filename / base)
  (setq base (if (and *ocs-py-dir* (/= *ocs-py-dir* ""))
               *ocs-py-dir*
               (strcat (getenv "APPDATA") "/OpenCADStudio/plugins/my.ocs.tools/OCS-py")
             )
  )
  (strcat base "/" filename)
)
(defun c:TXTCURVEDLG ( / dcl_id status txt hgt spc off lyr rev )
  (setq dcl_id (load_dialog (_ocs-dcl-path "txtcurve.dcl")))
  (if (not (new_dialog "txtcurve_dialog" dcl_id))
    (progn
      (princ "\nError: Could not load txtcurve.dcl")
      (exit)
    )
  )

  (setq txt "TEXT ALONG SPLINE"
        hgt "2.5"
        spc "1.0"
        off "0.5"
        lyr "CURVE-TEXT"
        rev "0"
  )

  (action_tile "accept"
    "(setq txt (get_tile \"txt_str\")
           hgt (get_tile \"txt_height\")
           spc (get_tile \"char_spacing\")
           off (get_tile \"offset_dist\")
           lyr (get_tile \"layer_name\")
           rev (get_tile \"reverse_dir\"))
     (done_dialog 1)"
  )


  (setq status (start_dialog))
  (unload_dialog dcl_id)

  (if (= status 1)
    (progn
      (_set-txtcurve-xdata txt hgt spc off lyr rev)
      (princ (strcat "\nSaved Text-on-Curve settings ('" txt "', H=" hgt "). Click 'Text on Curve' to select your spline!"))
    )
    (princ "\nDialog cancelled.")
  )
  (princ)
)
