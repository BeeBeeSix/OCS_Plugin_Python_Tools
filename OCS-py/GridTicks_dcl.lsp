(defun _set-gtd-cfg-xdata (gs tl lel rl bl ds / ss ent edata xdata)
  (regapp "OCS_PY_CFG")
  ;; Delete any existing config Point so entmod never fails on duplicate -3 XDATA
  (setq ss (ssget "_X" '((0 . "POINT") (8 . "OCS-PY-CFG-GTD"))))
  (if ss
    (entdel (ssname ss 0))
  )
  (entmake '((0 . "POINT") (8 . "OCS-PY-CFG-GTD") (10 0.0 0.0 0.0)))
  (setq ent (entlast))
  (setq edata (entget ent))
  (setq xdata
    (list
      (list -3
        (list "OCS_PY_CFG"
          (cons 1000 "tool=GTD")
          (cons 1000 (strcat "gs=" gs))
          (cons 1000 (strcat "tl=" tl))
          (cons 1000 (strcat "lel=" lel))
          (cons 1000 (strcat "rl=" rl))
          (cons 1000 (strcat "bl=" bl))
          (cons 1000 (strcat "ds=" (rtos ds 2 6)))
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


(defun c:GTDDLG ( / names dcl_id userclick index gs tl lel rl bl ds )
  (setq names '("10" "20" "25" "50" "100" "200" "250" "500" "1000" "2000" "2500" "5000" "10000" "100000"))
  (setq lel "1" rl "1" tl "1" bl "1" index 5)

  (setq dcl_id (load_dialog (_ocs-dcl-path "GridTicks.dcl")))

  (if (not (new_dialog "dcl1" dcl_id))
    (progn
      (princ "\nError: Could not load GridTicks.dcl")
      (exit)
    )
  )

  (start_list "lb1")
  (mapcar 'add_list names)
  (end_list)

  (set_tile "lb1" "5")
  (set_tile "rb1" "1")
  (set_tile "rb3" "1")
  (set_tile "rb5" "1")
  (set_tile "rb7" "1")

  (action_tile "rb1" "(setq lel \"1\")")
  (action_tile "rb2" "(setq lel \"0\")")
  (action_tile "rb3" "(setq rl \"1\")")
  (action_tile "rb4" "(setq rl \"0\")")
  (action_tile "rb5" "(setq tl \"1\")")
  (action_tile "rb6" "(setq tl \"0\")")
  (action_tile "rb7" "(setq bl \"1\")")
  (action_tile "rb8" "(setq bl \"0\")")
  (action_tile "accept" "(setq index (atoi (get_tile \"lb1\"))) (done_dialog 1)")
  (action_tile "cancel" "(done_dialog 0)")

  (setq userclick (start_dialog))
  (unload_dialog dcl_id)

  (if (= userclick 1)
    (progn
      (setq gs (nth index names))
      (setq csv (getvar "CANNOSCALEVALUE"))
      (if (and csv (> csv 0.0))
        (setq ds (/ 1.0 csv))
        (setq ds (getvar "DIMSCALE"))
      )
      (if (<= ds 0.0) (setq ds 1.0))

      (_set-gtd-cfg-xdata gs tl lel rl bl ds)
      (princ (strcat "\nSaved Grid-Ticks settings (Spacing=" gs ", ds=" (rtos ds 2 4) "). Click 'Grid Ticks' to pick corners!"))
    )
    (princ "\nDialog cancelled.")
  )
  (princ)
)

