(defun c:OCS_SYNC_SCALE ( / csv ds scl ss ent edata xdata )
  (setq csv (getvar "CANNOSCALEVALUE"))
  (if (and csv (> csv 0.0))
    (setq scl (/ 1.0 csv))
    (progn
      (setq ds (getvar "DIMSCALE"))
      (if (> ds 0.0)
        (setq scl (* 0.001 ds))
        (setq scl 0.2)
      )
    )
  )
  (regapp "OCS_PY_CFG")
  (setq ss (ssget "_X" '((0 . "POINT") (8 . "OCS-PY-LIVE-SCALE"))))
  (if ss
    (setq ent (ssname ss 0))
    (progn
      (entmake '((0 . "POINT") (8 . "OCS-PY-LIVE-SCALE") (10 0.0 0.0 0.0)))
      (setq ent (entlast))
    )
  )
  (setq edata (entget ent))
  (setq xdata
    (list
      (list -3
        (list "OCS_PY_CFG"
          (cons 1000 "tool=LIVE_SCALE")
          (cons 1000 (strcat "scale=" (rtos scl 2 6)))
        )
      )
    )
  )
  (entmod (append edata xdata))
  (princ)
)
