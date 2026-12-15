(defun _ocs-dcl-path (filename / base)
  (setq base (if (and *ocs-py-dir* (/= *ocs-py-dir* ""))
               *ocs-py-dir*
               (strcat (getenv "APPDATA") "/OpenCADStudio/plugins/my.ocs.tools/OCS-py")
             )
  )
  (strcat base "/" filename)
)

(defun _read-xdata-kv (ent app / xd pairs out item s eqpos)
  (setq out '())
  (setq xd (assoc -3 (entget ent (list app))))
  (if xd
    (progn
      (setq pairs (cdr (assoc app (cdr xd))))
      (foreach item pairs
        (if (= (car item) 1000)
          (progn
            (setq s (cdr item))
            (setq eqpos (vl-string-search "=" s))
            (if eqpos
              (setq out (cons (cons (substr s 1 eqpos) (substr s (+ eqpos 2))) out))
            )
          )
        )
      )
    )
  )
  out
)

(defun _find-target-curve ( / ss i ent kv owner_h h_ent )
  (setq ss (ssget "_I"))
  (if (not ss) (setq ss (ssget "_P")))
  (if ss
    (progn
      (setq i 0)
      (while (< i (sslength ss))
        (setq ent (ssname ss i))
        (setq kv (_read-xdata-kv ent "OCS_PY_CFG"))
        (cond
          ((= (cdr (assoc "tool" kv)) "TXTCURVE_LINK")
           (setq i (sslength ss))
          )
          ((= (cdr (assoc "tool" kv)) "TXTCURVE_CHAR")
           (setq owner_h (cdr (assoc "owner" kv)))
           ;; Find the entity whose handle matches owner_h
           (setq ent (_find-ent-by-handle owner_h))
           (setq i (sslength ss))
          )
          (t (setq ent nil))
        )
        (setq i (1+ i))
      )
    )
  )
  ent
)

(defun _find-ent-by-handle (h_str / ss i e ed found)
  (setq found nil)
  (setq ss (ssget "_X" '((-3 ("OCS_PY_CFG")))))
  (if ss
    (progn
      (setq i 0)
      (while (and (< i (sslength ss)) (not found))
        (setq e (ssname ss i))
        (setq ed (entget e))
        ;; Match decimal or hex handle string
        (if (= (strcase (cdr (assoc 5 ed))) (strcase h_str))
          (setq found e)
        )
        (setq i (1+ i))
      )
    )
  )
  found
)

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



(defun _write-txtcurve-xdata (ent tool_tag txt hgt spc off lyr rev scl / edata xdata)
  (regapp "OCS_PY_CFG")
  (setq edata (entget ent))
  (setq xdata
    (list
      (list -3
        (list "OCS_PY_CFG"
          (cons 1000 (strcat "tool=" tool_tag))
          (cons 1000 (strcat "text=" txt))
          (cons 1000 (strcat "height=" hgt))
          (cons 1000 (strcat "spacing=" spc))
          (cons 1000 (strcat "offset=" off))
          (cons 1000 (strcat "layer=" lyr))
          (cons 1000 (strcat "reverse=" rev))
          (cons 1000 (strcat "scale=" (rtos scl 2 6)))
        )
      )
    )
  )
  (entmod (append edata xdata))
)


(defun c:TXTCURVEDLG ( / dcl_id status target_curve kv txt hgt spc off lyr rev cfg_ss cfg_ent )
  (setq target_curve (_find-target-curve))
  (setq kv (if target_curve (_read-xdata-kv target_curve "OCS_PY_CFG") nil))

  ;; If no linked curve is selected, fall back to global defaults point
  (if (not kv)
    (progn
      (setq cfg_ss (ssget "_X" '((0 . "POINT") (8 . "OCS-PY-CFG-TXTCURVE"))))
      (if cfg_ss
        (setq kv (_read-xdata-kv (ssname cfg_ss 0) "OCS_PY_CFG"))
      )
    )
  )

  (setq txt (if (assoc "text" kv)    (cdr (assoc "text" kv))    "TEXT ALONG SPLINE")
        hgt (if (assoc "height" kv)  (cdr (assoc "height" kv))  "2.5")
        spc (if (assoc "spacing" kv) (cdr (assoc "spacing" kv)) "1.0")
        off (if (assoc "offset" kv)  (cdr (assoc "offset" kv))  "0.5")
        lyr (if (assoc "layer" kv)   (cdr (assoc "layer" kv))   "CURVE-TEXT")
        rev (if (assoc "reverse" kv) (cdr (assoc "reverse" kv)) "0")
  )

  (setq dcl_id (load_dialog (_ocs-dcl-path "TextOnCurve.dcl")))
  (if (not (new_dialog "txtcurve_dialog" dcl_id))
    (progn
      (princ "\nError: Could not load TextOnCurve.dcl")
      (exit)
    )
  )

  ;; Populate DCL tiles with current curve or global values
  (set_tile "txt_str"      txt)
  (set_tile "txt_height"   hgt)
  (set_tile "char_spacing" spc)
  (set_tile "offset_dist"  off)
  (set_tile "layer_name"   lyr)
  (set_tile "reverse_dir"  rev)

  (action_tile "accept"
    "(setq txt (get_tile \"txt_str\")
           hgt (get_tile \"txt_height\")
           spc (get_tile \"char_spacing\")
           off (get_tile \"offset_dist\")
           lyr (get_tile \"layer_name\")
           rev (get_tile \"reverse_dir\"))
     (done_dialog 1)"
  )
  (action_tile "cancel" "(done_dialog 0)")

  (setq status (start_dialog))
  (unload_dialog dcl_id)

  (if (= status 1)
    (progn
      (setq scl (_get-anno-scale-m))
      ;; 1. Update global config point for future curves
      (setq cfg_ss (ssget "_X" '((0 . "POINT") (8 . "OCS-PY-CFG-TXTCURVE"))))
      (if cfg_ss
        (setq cfg_ent (ssname cfg_ss 0))
        (progn
          (entmake '((0 . "POINT") (8 . "OCS-PY-CFG-TXTCURVE") (10 0.0 0.0 0.0)))
          (setq cfg_ent (entlast))
        )
      )
      (_write-txtcurve-xdata cfg_ent "TXTCURVE" txt hgt spc off lyr rev scl)

      ;; 2. If a linked spline (or its character) was selected, update its XDATA directly
      (if target_curve
        (progn
          (_write-txtcurve-xdata target_curve "TXTCURVE_LINK" txt hgt spc off lyr rev scl)
          (princ (strcat "\nUpdated linked spline text to '" txt "' (scale=" (rtos scl 2 4) "). Click 'Update Curve Text' to redraw!"))
        )
        (princ (strcat "\nSaved default Text-on-Curve settings ('" txt "', scale=" (rtos scl 2 4) ")."))
      )
    )
    (princ "\nDialog cancelled.")
  )

  (princ)
)
