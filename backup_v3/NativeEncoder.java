import com.github.unidbg.AndroidEmulator;
import com.github.unidbg.arm.backend.Unicorn2Factory;
import com.github.unidbg.linux.android.AndroidEmulatorBuilder;
import com.github.unidbg.linux.android.AndroidResolver;
import com.github.unidbg.linux.android.dvm.*;
import com.github.unidbg.memory.Memory;

import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.HexFormat;

public class NativeEncoder {

    public static void main(String[] args) throws Exception {

        AndroidEmulator emulator =
                AndroidEmulatorBuilder.for64Bit()
                        .setProcessName("com.yj.led")
                        .addBackendFactory(
                                new Unicorn2Factory(true)
                        )
                        .build();

        try {

            Memory memory = emulator.getMemory();

            memory.setLibraryResolver(
                    new AndroidResolver(23)
            );

            File apk = new File(
                    System.getProperty("user.home")
                    + "/Downloads/LED+space_1.3.6.29_APKPure.apk"
            );

            VM vm = emulator.createDalvikVM(apk);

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

            String bitmap = Files.readString(
                    Path.of("../mike_bitmap_base64.txt")
            ).trim();

            String json = """
                {
                  "sno": "4294901763",
                  "ids_dev": "",
                  "pkts_program": {
                    "id_pro": 19,
                    "property_pro": {
                      "gray": 4,
                      "height": 128,
                      "width": 96,
                      "play_loop": 1,
                      "send_gif_src": 1,
                      "time_sync_ex": 0,
                      "type_color": 3,
                      "type_pro": 0
                    },
                    "list_region": [
                      {
                        "info_pos": {
                          "h": 128,
                          "w": 96,
                          "x": 0,
                          "y": 0
                        },
                        "list_item": [
                          {
                            "data_save": 0,
                            "info_animate": {
                              "model_normal": 1,
                              "speed": 1,
                              "time_stay": 3
                            },
                            "info_border": {
                              "fixed_value": 0,
                              "type": "fixed"
                            },
                            "type_item": "graphic",
                            "zip_bmp": "%s"
                          }
                        ]
                      }
                    ]
                  }
                }
                """.formatted(bitmap);

            Files.writeString(
                    Path.of("../mike_program.json"),
                    json
            );

            System.out.println(
                    "Encoding official-style program..."
            );

            System.out.println("Width: 96");
            System.out.println("Height: 128");
            System.out.println("Gray: 4");
            System.out.println("Device model: tc");
            System.out.println("send_gif_src: 1");
            System.out.println("Program ID: 19");

            DvmObject<?> result =
                    instance.callJniMethodObject(
                            emulator,
                            "parseJson(Ljava/lang/String;I)[B",
                            new StringObject(vm, json),
                            0xFFFF0004
                    );

            if (result == null) {
                throw new IllegalStateException(
                        "Native encoder returned null"
                );
            }

            byte[] packet = (byte[]) result.getValue();

            if (packet == null || packet.length == 0) {
                throw new IllegalStateException(
                        "Native encoder returned empty data"
                );
            }

            Files.write(
                    Path.of("../mike_led_packet.bin"),
                    packet
            );

            System.out.println();
            System.out.println("Encoding successful!");
            System.out.println(
                    "Packet size: " + packet.length
            );

            System.out.println(
                    "First bytes: "
                    + HexFormat.ofDelimiter(" ").formatHex(
                            Arrays.copyOf(
                                    packet,
                                    Math.min(100, packet.length)
                            )
                    )
            );

            System.out.println(
                    "Saved: mike_led_packet.bin"
            );

        } finally {
            emulator.close();
        }
    }
}