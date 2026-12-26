#include "precomp.h"
#include "opcontext.h"
#include "opbehavior.h"
#include "scriptnametable.h"
#include "opcode.h"
#include "framework/tfb/reader.h"
#include <string.h>
#include <vector>
namespace Script
{
    // TODO: global symbol table; must be at namespace scope (local types
    // have no linkage and can't be template args in VC7.1)
    struct SymbolTableEntry
    {
        int objAndFlag;
        int nameHash;
    };

    // GLOBAL: GAME 0x0061f874
    SymbolScope *tfb_scopes;
    // GLOBAL: GAME 0x0061f87c
    int g_tfbNextInstrPos;
    // GLOBAL: GAME 0x0061f884
    char *g_tfbLoadArg;
    // GLOBAL: GAME 0x0061f890
    int *tfb_opArena;
    // OpContext::OpContext() {}

    // FUNCTION: GAME 0x004349e0
    bool OpContext::Load(char *pszTypeName, unsigned char **ppData)
    {
        bool ret;

        g_tfbLoadArg = pszTypeName;
        g_tfbNextInstrPos = 0;
        g_tfbReadPos = 0;
        g_tfbReadBuf = *ppData;
        ops = NULL;

        char typeName[0x100];
        TFBRead_pstr(typeName);

        // TODO: URENT: FIXME: TEMP: original allocates this in ScriptReference::resolveOrDeclareSymbol (not decompiled
        // yet)
        if (tfb_scopes == NULL)
            tfb_scopes = RWS_NEW SymbolScope[3];

        unsigned arenaDwords;
        if (strcmp(typeName, GetTypeName()) == 0 && (TFBRead_u32(&arenaDwords), arenaDwords != 0))
        {
            tfb_opArena = (int *)RWS_OP_NEW(arenaDwords * 4);
            OpContext *savedCurrentScript = tfb_currentScript;
            RwUInt32 savedPC = tfb_current_instruction_index;
           

            NameTable opcodeNames;
            opcodeNames.Read();
            tfb_scopes[0].table.Read();
            tfb_scopes[1].table.Read();

            unsigned int instrCount;
            TFBRead_u32(&instrCount);
            if (instrCount < 3)
            {
                instrCount = 0;
            }
            int *arena = tfb_opArena;
            tfb_opArena = arena + instrCount + 1;
            ops = (OpCode **)arena;

            unsigned int declCount = tfb_scopes[1].table.size();
            this->locals = (ScriptReference **)RWS_OP_NEW((declCount - 1) * sizeof(ScriptReference *));
            this->localCount = 0;

            // LdTypeList *types = TFB_GetTypeList();

            NameEntry *entry = &tfb_scopes[1].table.front();
            for (unsigned i = 0; i < tfb_scopes[1].table.size() - 1; entry++, i++)
            {
                DECOMP_DEBUG_PRINT("I: %u %s", i, entry->name);

                char declName[0x100];
                char declSubType[0x100];
                char declType[0x100];
                SplitTypedName(entry->name, declName, declSubType, declType);

                // TODO: FIXME: Get real registry here (temporary empty stand-in)
                static std::vector<ScriptReference *> s_tmpTypeRegistry;
                std::vector<ScriptReference *> *typeRegistry = &s_tmpTypeRegistry;

                unsigned typeIdx = 0;
                for (unsigned i = 0; i < typeRegistry->size(); ++i)
                {
                    if (_stricmp(declType, (*typeRegistry)[i]->GetName()) == 0)
                        break; // found
                }

                // Is this a XX::behavior::XX (or XX::behavior)
                if (_stricmp(declSubType, TFBType_Behavior()->GetTypeName()) == 0)
                {
                    TFBType_Behavior()->resolveOrDeclareSymbol(this, declName, NULL);
                    continue;
                }

                /*ScriptReference *valueType = typeRegistry[typeIdx] == TFBType_ValueInterface() ?
                TFBType_IntMeasurement() : typeRegistry[typeIdx];

                if (_stricmp(declSubType, TFBType_UserReference()->GetTypeName()) == 0) // XX::user::XX
                {
                    TFBType_UserReference()->resolveOrDeclareSymbol(
                        this, declName, valueType);
                }
                else // Anything else interpretet as type set? TODO: confirm
                {
                    // TODO: RE ENABLE, disabled because TFBType_ReferenceSet isnt defined yet
                    //TFBType_ReferenceSet()->resolveOrDeclareSymbol(
                    //    this, declName, valueType);
                }*/
            }

            // -PLACEHOLDER DECMP 188-287

            tfb_current_instruction_index = 0;
            if (instrCount != 0)
            {
                int specialIdx = 0;

                while (tfb_current_instruction_index < instrCount)
                {
                    OpCode *pOp = (OpCode *)tfb_opArena;
                    unsigned char opcode;
                    unsigned int flags;
                    unsigned char size;
                    TFBRead_u8(&opcode);
                    TFBRead_u32(&flags);
                    TFBRead_u8(&size);

                    // TODO: Make this actually a global
                    int tfb_nextInstrPos;

                    tfb_nextInstrPos = g_tfbReadPos + size;
                    if (opcode == 0xff)
                    {
                        switch (specialIdx)
                        {
                        case 0:
                            pOp = new (tfb_opArena) OpPreScript("PRESCRIPT");
                            tfb_opArena += sizeof(OpPreScript) / sizeof(int);
                            break;
                        case 1:
                            pOp = new (tfb_opArena) OpStartup("STARTUP");
                            tfb_opArena += sizeof(OpStartup) / sizeof(int);
                            break;
                        case 2:
                            pOp = new (tfb_opArena) OpShutDown("SHUTDOWN");
                            tfb_opArena += sizeof(OpShutDown) / sizeof(int);
                            break;
                        case 3:
                            (*this->ops)[1].flags = tfb_current_instruction_index;
                        default: // Its an behavior
                            pOp = (OpCode *)this->locals[specialIdx - 3];
                        }
                        pOp[1].flags = tfb_current_instruction_index;
                        specialIdx++;
                    }
                    else if ((flags & 0x40) == 0)
                    {
                        // 0x40: Is Disabled?
                        std::vector<SymbolTableEntry> tfb_globalSymbols;

                        unsigned symIdx = -1;
                        for (unsigned i = 0; i < tfb_globalSymbols.size(); i++)
                            if (tfb_globalSymbols[i].nameHash == opcodeNames[opcode].nameHash)
                            {
                                symIdx = i;
                                break;
                            }

                        OpCode *opProto;
                        if (symIdx < 0x3fc0d)
                            opProto = (OpCode *)(tfb_globalSymbols[symIdx].objAndFlag & ~1);
                        else
                            opProto = (OpCode *)tfb_currentScript->locals[symIdx - 0x3fc0d];

                        pOp = opProto->Clone();
                    }
                    else
                    {
                        pOp = NULL;
                    }

                    if (pOp != NULL)
                    {
                        pOp->flags = flags;
                        // DAT_0061f880 = pOp;
                        // if (DAT_0061f89c != (void *)0x0)
                        //{
                        //     RWSFree(DAT_0061f89c);
                        // }
                        // DAT_0061f89c = (void *)0x0;
                        //_DAT_0061f8a0 = 0;
                        //_DAT_0061f8a4 = 0;
                        // DAT_0061f870 = 0;
                        pOp->Parse();
                    }

                    this->ops[tfb_current_instruction_index] = pOp;
                    g_tfbReadPos = tfb_nextInstrPos;
                    tfb_current_instruction_index++;
                    tfb_nextInstrPos = 0;
                }
            }

            // TODO: RE ENABLE
            // if (ops != NULL)
            //{
            //    ops[tfb_current_instruction_index] = NULL;
            //}
            tfb_current_instruction_index = savedPC;
            tfb_currentScript = savedCurrentScript;
            tfb_scopes[1].map.clear();
            tfb_scopes[1].table.Clear();
            tfb_scopes[0].table.Clear();
            ret = this->ops != NULL;
        }
        else
        {
            ret = false;
        }

        return ret;
    }

} // namespace Script
