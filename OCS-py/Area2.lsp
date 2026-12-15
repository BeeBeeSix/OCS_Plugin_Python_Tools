(defun _py-escape (s / i len ch out)
  (setq out "" i 1 len (strlen s))
  (while (<= i len)
    (setq ch (substr s i 1))
    (cond
      ((= ch "\\") (setq out (strcat out "\\\\")))
      ((= ch "\"") (setq out (strcat out "\\\"")))
      (t (setq out (strcat out ch)))
    )
    (setq i (1+ i))
  )
  out
)

(defun run-py-file (filepath / fp line code)
  (setq fp (open filepath "r"))
  (if fp
    (progn
      (setq code "")
      (while (setq line (read-line fp))
        (setq code (strcat code (_py-escape line) "\\n"))
      )
      (close fp)
      (command "PY_EVAL" (strcat "__import__('ocs') and exec(\"" code "\", {'ocs': __import__('ocs')})"))
    )
    (princ (strcat "\nError: Could not open Python file: " filepath))
  )
  (princ)
)

(defun c:AREA2 ( / )
  (run-py-file "F:/OCS-Py/Area.py")
)
