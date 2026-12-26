#ifndef __OPCODE__
#define __OPCODE__

#include "scriptreference.h"
#include "opcontext.h"

namespace Script
{
    extern RwUInt32 tfb_current_instruction_index;
    extern OpContext *tfb_currentScript;
    extern int *tfb_opArena;

    enum ScriptBlockKind {
        SCRIPT_BLOCK_NONE       = 0,
        SCRIPT_BLOCK_GENERIC    = 1,
        SCRIPT_BLOCK_CONTROL    = 2,
        SCRIPT_BLOCK_SET_OP     = 3,   // check FOV / find subset
        SCRIPT_BLOCK_MESSAGE    = 4,
        SCRIPT_BLOCK_IF_ELSE    = 5,
        SCRIPT_BLOCK_FIND_VAR   = 6,
        SCRIPT_BLOCK_VALUE_LOOP = 100,
        SCRIPT_BLOCK_FOR_EACH   = 101,
    };

    ScriptReference *TFBType_OpCode(void);

    // VTABLE: GAME 0x005cdc80
    class OpCode : public ScriptReference
    {
    public:
        // Tag selecting the constructor used only by the TFBType_OpCode()
        // singleton, which declares the built-in op symbols.
        struct TypeObject {};

        OpCode() {}
        explicit OpCode(TypeObject)
        {
            // TODO: IMPLEMENT DECLARE
        }

        // FUNCTION: GAME 0x0042f7a0
        virtual const char *GetName() { return "op-code"; }

        // SYNTHETIC: GAME 0x004314a0
        // Script::OpCode::`scalar deleting destructor'
        virtual ~OpCode();

        // FUNCTION: GAME 0x0043efe0 FOLDED
        virtual int GetKind() { return 1; }

        // FUNCTION: GAME 0x00431870
        virtual ScriptReference *GetType() {
            return TFBType_OpCode();
        }
        
        // FUNCTION: GAME 0x0043e6f0 FOLDED
        virtual int BlockType() { return SCRIPT_BLOCK_NONE; }

        // FUNCTION: GAME 0x0043e6f0 FOLDED
        virtual OpCode *Clone() { return NULL; }

        virtual int Execute();

        // FUNCTION: GAME 0x0043e6f0 FOLDED
        virtual int Parse() { return 0; }

    public:
        RwUInt32 flags;
    };

    class OpBlock : public OpCode
    {
        public:
            OpBlock() { flags = 1; }

            // FUNCTION: GAME 0x0043efe0 FOLDED
            virtual int BlockType() { return SCRIPT_BLOCK_GENERIC; }
    };
}

#endif