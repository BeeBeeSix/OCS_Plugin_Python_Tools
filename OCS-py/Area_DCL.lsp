(defun _get-anno-scale-m ( / csv ds )
  ;; OCS returns CANNOSCALEVALUE = paper mm per 1 model meter:
  ;;   1:100  -> csv = 10.0 -> 1.0 / 10.0 = 0.10 m per paper mm (2.5 mm -> 0.25 m)
  ;;   1:200m -> csv = 5.0  -> 1.0 / 5.0  = 0.20 m per paper mm (2.5 mm -> 0.50 m)
  (setq csv (getvar "CANNOSCALEVALUE"))
  (if (and csv (> csv 0.0))
    (/ 1.0 csv)
    (progn
      (setq ds (getvar "DIMSCALE"))
      (if (> ds 0.0) (* 0.001 ds) 0.2)
    )
  )
)

(defun _set-area-cfg-xdata (pfx hgt dec_idx unit_idx lyr clr scl / ss ent edata xdata)
  (regapp "OCS_PY_CFG")
  (setq ss (ssget "_X" '((0 . "POINT") (8 . "OCS-PY-CFG-AREA"))))
  (if ss
    (setq ent (ssname ss 0))
    (progn
      (entmake '((0 . "POINT") (8 . "OCS-PY-CFG-AREA") (10 0.0 0.0 0.0)))
      (setq ent (entlast))
    )
  )
  (setq edata (entget ent))
  (setq xdata
    (list
      (list -3
        (list "OCS_PY_CFG"
          (cons 1000 "tool=AREA2")
          (cons 1000 (strcat "prefix=" pfx))
          (cons 1000 (strcat "height=" hgt))
          (cons 1000 (strcat "decimals=" dec_idx))
          (cons 1000 (strcat "unit_idx=" unit_idx))
          (cons 1000 (strcat "layer=" lyr))
          (cons 1000 (strcat "clear=" clr))
          (cons 1000 (strcat "scale=" (rtos scl 2 6)))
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

(defun c:AREADLG ( / dcl_id status pfx hgt dec_idx unit_idx lyr clr scl )
  (setq dcl_id (load_dialog (_ocs-dcl-path "Area.dcl")))
  (if (not (new_dialog "area_dialog" dcl_id))
    (progn
      (princ "\nError: Could not load Area.dcl")
      (exit)
    )
  )

  (setq pfx ""
        hgt "2.5"
        dec_idx "2"
        unit_idx "0"
        lyr "AREA-FIELDS"
        clr "1"
  )

  (action_tile "accept"
    "(setq pfx (get_tile \"prefix_txt\")
           hgt (get_tile \"txt_height\")
           dec_idx (get_tile \"decimals\")
           unit_idx (get_tile \"units\")
           lyr (get_tile \"layer_name\")
           clr (get_tile \"clear_old\"))
     (done_dialog 1)"
  )
  (action_tile "cancel" "(done_dialog 0)")

  (setq status (start_dialog))
  (unload_dialog dcl_id)

  (if (= status 1)
    (progn
      (setq scl (_get-anno-scale-m))
      (_set-area-cfg-xdata pfx hgt dec_idx unit_idx lyr clr scl)
      (princ (strcat "\nSaved Area settings (Height=" hgt " mm, scale=" (rtos scl 2 4) ", Layer=" lyr ")."))
    )
    (princ "\nDialog cancelled.")
  )
  (princ)
)
