

---

## Work rules from the harness

These rules add to the task above. Where the task says something else, the task comes first. If the
task sets no numeric limit and no quantity to make as low or as high as possible, rules 1 and 2 ask
for nothing.

1. Check the saved files with a program. Before you finish, write one check script in Python and run
   it. The script opens the final deliverable files from disk, as they are saved. It does not use a
   value that you keep in memory, in your notes, or in the script that made the files. For every
   numeric limit, band or balance that the task or its documents set, and for every item that it
   applies to (each circuit, zone, member, stream or stage), the script reads or calculates the value
   from the saved files, compares it with the limit, and prints one line: the limit, where it is
   stated, the item, the value, and MET or NOT MET. Every limit that you list in a register or a table
   has such a line. A table that you write by hand does not replace the script.
2. A line that says NOT MET is a fault of the design. Change the design, build the files again and
   run the script again. A sentence that explains the gap is not a correction. Finish when no line
   says NOT MET. If one stays, state it with its cause in your summary.
3. Search for the best design with a program. If the task states a quantity to make as low or as
   high as possible (for example cost, weight, energy or time), do not stop at the first design that
   works. Search with a program over the choices that the task leaves to you. Keep only designs for
   which every line of the check script says MET. Deliver the best one that you found.
4. Keep scripts small. Put the checks in their own file. Change a long script with an edit of the
   part that changes; do not write a long file again in full.
5. The check script is your tool. Do not put it in the deliverable unless the task asks for it.
