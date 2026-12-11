//Asks for a SEL file (RSO file with symbols for the main DOL)
//and applies the symbols to one section of the DOL.
//For this to work, one memory block should line up with the
//target section.
//
//It also automatically tries to demangle the symbol with DemanglerCmd.
//@author Soiryl
//@category Wii
//@keybinding 
//@menupath 
//@toolbar 
//@runtime Java

import ghidra.app.script.GhidraScript;
import ghidra.program.model.sourcemap.*;
import ghidra.program.model.lang.protorules.*;
import ghidra.program.model.mem.*;
import ghidra.program.model.lang.*;
import ghidra.program.model.pcode.*;
import ghidra.program.model.data.ISF.*;
import ghidra.program.model.gclass.*;
import ghidra.program.model.util.*;
import ghidra.program.model.reloc.*;
import ghidra.program.model.data.*;
import ghidra.program.model.block.*;
import ghidra.program.model.symbol.*;
import ghidra.program.model.scalar.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.address.*;

import ghidra.app.cmd.label.*;

import java.io.*;
import java.nio.*;
import java.util.*;
import generic.stl.*;
import utilities.util.*;

public class ApplySELSymbolToDOL extends GhidraScript {
    //
    // RSO spec from https://wiki.axiodl.com/w/RSO_(File_Format)
    private class RSO {
        private ByteBuffer buf;
        private GhidraScript parent;

        RSO(File selfile, GhidraScript parent) throws Exception {
            this.buf = ByteBuffer.wrap(FileUtilities.getBytesFromFile(selfile)).order(ByteOrder.BIG_ENDIAN);
            this.parent = parent;
        }

        public int getExportSymbolTableOffset() {
            return this.buf.getInt(0x40);
        }

        public int getExportSymbolTableSize() {
            return this.buf.getInt(0x44);
        }
        
        public int getExportSymbolNamesOffset() {
            return this.buf.getInt(0x48);
        }

        public String getCStringFromBuf(int stringOffset) {
            int curOffset = stringOffset;
            StringBuilder result = new StringBuilder();

            while (true) {
                char curChar = (char) this.buf.get(curOffset);
                if (curChar == '\u0000') { break; }

                result.append(curChar);
                curOffset++;
            }

            return result.toString();
        }

        public List<Pair<String, Integer>> getSymbolTable() {
            int symbolTableSize = this.getExportSymbolTableSize();
            int symbolTableBegin = this.getExportSymbolTableOffset();
            int symbolTableEnd = symbolTableBegin + symbolTableSize;
            int sizeofSymbolTableEntry = 0x10;

            int symbolStringsBegin = this.getExportSymbolNamesOffset();

            ArrayList<Pair<String, Integer>> resultSymbolTable = new ArrayList<>();

            // If there are later symbols for other sections, skip them with a warning
            int firstDOLSection = this.buf.getInt(symbolTableBegin + 8);

            for(int curOffset = symbolTableBegin; curOffset < symbolTableEnd; curOffset += sizeofSymbolTableEntry) {
                int symbolNameOffset = this.buf.getInt(curOffset + 0) + symbolStringsBegin;
                String symbolName = this.getCStringFromBuf(symbolNameOffset);

                int symbolOffsetInDOLSection = this.buf.getInt(curOffset + 4);

                int DOLSection = this.buf.getInt(curOffset + 8);
                if (DOLSection != firstDOLSection) {
                    parent.printf("[WARN]\tSymbol %s appears in section %d instead of %d. Skipping.\n", symbolName, DOLSection, firstDOLSection);
                    continue;
                }

                resultSymbolTable.add(new Pair(symbolName, symbolOffsetInDOLSection));
            }

            return resultSymbolTable;
        }
    }

    public void run() throws Exception {
        FunctionManager functionManager = this.currentProgram.getFunctionManager();

        File selfile = this.askFile("SEL File Selection", "Use");
        RSO sel = new RSO(selfile, this);
        List<Pair<String, Integer>> symbolTable = sel.getSymbolTable();

        List<MemoryBlock> memoryBlocks = Arrays.asList(this.getMemoryBlocks());
        MemoryBlock applyingBlock = this.askChoice("Memory Section Selection",
                "Select Memory Section to apply symbols to (Hint: main .text section)",
                memoryBlocks, memoryBlocks.get(0)
        );

        Address applyingStartAddress = applyingBlock.getAddressRange().getMinAddress();
        //this.printf("Start Address of section: %s\n", applyingStartAddress);

        symbolTable.stream().forEach(pair -> {
            String symbolName = pair.first;
            int symbolOffsetInDOLSection = pair.second.intValue();

            Address symbolAddress = applyingStartAddress.add(symbolOffsetInDOLSection);
            this.printf("[LOG]\tApplying symbol %s at Address %s.\n", symbolName, symbolAddress.toString(true));
            try {
                this.createLabel(symbolAddress, symbolName, true);
                if (functionManager.getFunctionAt(symbolAddress) != null) {
                    // Remove function first, otherwise the new function signature cannot be applied
                    functionManager.removeFunction(symbolAddress);
                }
                DemanglerCmd cmd = new DemanglerCmd(symbolAddress, symbolName);
                boolean demangleSuccess = cmd.applyTo(this.currentProgram, this.monitor);
                if (demangleSuccess) {
                    this.printf("[LOG]\tDemangled %s -> %s\n", symbolName, cmd.getResult());
                }
            } catch (Exception e) {
                this.printf("[WARN]\tException when applying symbol %s:\n%s\n", symbolName, e);
            }
        });
    }

}
