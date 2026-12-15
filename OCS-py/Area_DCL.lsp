(defun _set-area-cfg-xdata (pfx hgt dec_idx unit_idx lyr clr / ss ent edata xdata)
  (regapp "OCS_AREA_CFG")
  (setq ss (ssget "_X" '((0 . "POINT") (8 . "OCS-PY-CFG"))))
  (if ss
    (setq ent (ssname ss 0))
    (progn
      (entmake '((0 . "POINT") (8 . "OCS-PY-CFG") (10 0.0 0.0 0.0)))
      (setq ent (entlast))
    )
  )
  (setq edata (entget ent))
  (setq xdata
    (list
      (list -3
        (list "OCS_AREA_CFG"
          (cons 1000 (strcat "prefix=" pfx))
          (cons 1000 (strcat "height=" hgt))
          (cons 1000 (strcat "decimals=" dec_idx))
          (cons 1000 (strcat "unit_idx=" unit_idx))
          (cons 1000 (strcat "layer=" lyr))
          (cons 1000 (strcat "clear=" clr))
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
(defun c:AREADLG ( / dcl_id status pfx hgt dec_idx unit_idx lyr clr )
  (setq dcl_id (load_dialog (_ocs-dcl-path "area_dialog.dcl")))

  (if (not (new_dialog "area_dialog" dcl_id))
    (progn
      (princ "\nError: Could not load area_dialog.dcl")
      (exit)
    )
  )

  ;; Defaults
  (setq pfx ""
        hgt "2.5"
        dec_idx "2"
        unit_idx "0"
        lyr "AREA-FIELDS"
        clr "1"
  )

  (action_tile "prefix_txt" "(setq pfx $value)")
  (action_tile "txt_height" "(setq hgt $value)")
  (action_tile "decimals"   "(setq dec_idx $value)")
  (action_tile "units"      "(setq unit_idx $value)")
  (action_tile "layer_name" "(setq lyr $value)")
  (action_tile "clear_old"  "(setq clr $value)")
  (action_tile "accept"     "(done_dialog 1)")
  (action_tile "cancel"     "(done_dialog 0)")

  (setq status (start_dialog))
  (unload_dialog dcl_id)

  (if (= status 1)
    (progn
      (_set-area-cfg-xdata pfx hgt dec_idx unit_idx lyr clr)
      (princ (strcat "\nSaved DCL settings (Prefix='" pfx "', Height=" hgt ", Decimals=" dec_idx ", Layer=" lyr "). Run PY_RUN -> Area.py!"))
    )
    (princ "\nDialog cancelled.")
  )
  (princ)
)
