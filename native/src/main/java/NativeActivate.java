import com.github.unidbg.AndroidEmulator;
import com.github.unidbg.linux.android.AndroidEmulatorBuilder;
import com.github.unidbg.linux.android.AndroidResolver;
import com.github.unidbg.linux.android.dvm.*;
import com.github.unidbg.arm.backend.Unicorn2Factory;

import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HexFormat;

public class NativeActivate {

    public static void main(String[] args) throws Exception {

        int programId = args.length > 0
                ? Integer.parseInt(args[0])
                : 19;

        if (programId < 1 || programId > 60) {
            throw new IllegalArgumentException(
                    "Invalid program ID"
            );
        }

        AndroidEmulator emulator =
                AndroidEmulatorBuilder.for64Bit()
                        .setProcessName("com.yj.led")
                        .addBackendFactory(
                                new Unicorn2Factory(true)
                        )
                        .build();

        try {

            emulator.getMemory().setLibraryResolver(
                    new AndroidResolver(23)
            );

            VM vm = emulator.createDalvikVM(
                    new File(
                            System.getProperty("user.home"),
                            "Downloads/LED+space_1.3.6.29_APKPure.apk"
                    )
            );

            vm.setJni(new AbstractJni() {});
            vm.setVerbose(false);

            DalvikModule dm = vm.loadLibrary(
                    new File("libys_parse_tlv.so"),
                    false
            );

            dm.callJNI_OnLoad(emulator);

            DvmClass cmdUtils = vm.resolveClass(
                    "com/yj/led/utils/CmdUtils"
            );

            DvmObject<?> instance =
                    cmdUtils.newObject(null);

            int sequence = 0xFFFF001E;

            long sno = Integer.toUnsignedLong(
                    sequence
            );

            String json = """
                {
                    "cmd": {
                        "dispatch": {
                            "type": 1,
                            "id_pro": %d,
                            "play_fixed_time": 32767
                        }
                    },
                    "ids_dev": "",
                    "sno": %d
                }
                """.formatted(programId, sno);

            System.out.println(
                    "Activating program " + programId
            );

            DvmObject<?> result =
                    instance.callJniMethodObject(
                            emulator,
                            "parseJson(Ljava/lang/String;I)[B",
                            new StringObject(vm, json),
                            sequence
                    );

            if (result == null ||
                    !(result.getValue() instanceof byte[] bytes) ||
                    bytes.length == 0) {

                throw new IllegalStateException(
                        "Activation encoding failed."
                );
            }

            Files.write(
                    Path.of("../mike_activate.bin"),
                    bytes
            );

            System.out.println(
                    "Packet size: " + bytes.length
            );

            System.out.println(
                    "HEX: " +
                    HexFormat.ofDelimiter(" ")
                            .formatHex(bytes)
            );

            System.out.println(
                    "Saved: mike_activate.bin"
            );

        } finally {

            emulator.close();

        }
    }
}