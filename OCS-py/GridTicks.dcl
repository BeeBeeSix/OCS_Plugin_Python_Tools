dcl1  : dialog {				//dialog name
          label = "GRID-TICKS" ;		//give it a label

	: row {					//define a row
	  children_alignment = top ;		//align to top

	: popup_list {				//define list box
	  label = "GRID & LABEL SPACING:";	//give it a label
	  key = "lb1" ;				//give it a name
	}					//end list box
	}					//end row
	
	: row {					//define a row
	: radio_column {			//define radio column
	  label = "TOP-LABELS:";		//give it a label
       
	: radio_button {			//define radio button
	  label = "ON" ;			//give it a label
	  key = "rb5" ;				//give it a name
	}					//end radio button
	: radio_button {			//define radio button
	  label = "OFF" ;			//give it a label
	  key = "rb6" ;				//give it a name
	}					//end radio button
	}					//end radio column
	}					//end row
	: row {					//define a row
           alignment = centered;
					
	: radio_column {			//define radio column
	  label = "LEFT-LABELS:";		//give it a label
       
	: radio_button {			//define radio button
	  label = "ON" ;			//give it a label
	  key = "rb1" ;				//give it a name
	}					//end radio button
	: radio_button {			//define radio button
	  label = "OFF" ;			//give it a label
	  key = "rb2" ;				//give it a name
	}					//end radio button
	}					//end radio column
	: radio_column {			//define radio column
	  label = "RIGHT-LABELS:";		//give it a label
       
	: radio_button {			//define radio button
	  label = "ON" ;			//give it a label
	  key = "rb3" ;				//give it a name
	}					//end radio button
	: radio_button {			//define radio button
	  label = "OFF" ;			//give it a label
	  key = "rb4" ;				//give it a name
	}					//end radio button
	}					//end radio column
	}					//end row
	: row {					//define a row				
	: radio_column {			//define radio column
	  label = "BOTTOM-LABELS:";		//give it a label
       
	: radio_button {			//define radio button
	  label = "ON" ;			//give it a label
	  key = "rb7" ;				//give it a name
	}					//end radio button
	: radio_button {			//define radio button
	  label = "OFF" ;			//give it a label
	  key = "rb8" ;				//give it a name
	}					//end radio button
	}					//end radio column	
	}					//end row

	spacer ;				//add a space
	ok_cancel ;				//predefined OK/Cancel button

        
        }					//end dialog

