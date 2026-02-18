import SwiftUI

/// A settings section that shows saved gateways and lets the user switch, rename, or delete them.
struct SavedGatewayListView: View {
    @Environment(NodeAppModel.self) private var appModel: NodeAppModel
    @Environment(GatewayConnectionController.self) private var gatewayController: GatewayConnectionController

    @State private var savedGateways: [SavedGateway] = []
    @State private var activeStableID: String?
    @State private var connectingStableID: String?
    @State private var editingGateway: SavedGateway?
    @State private var editName: String = ""

    var body: some View {
        if !self.savedGateways.isEmpty {
            Section("Saved Gateways") {
                ForEach(self.savedGateways) { gw in
                    self.gatewayRow(gw)
                }
                .onDelete(perform: self.deleteGateways)
            }
            .onAppear { self.reload() }
            .onChange(of: self.appModel.gatewayServerName) { _, _ in self.reload() }
            .sheet(item: self.$editingGateway) { gw in
                self.renameSheet(gw)
            }
        } else {
            EmptyView()
                .onAppear { self.reload() }
        }
    }

    @ViewBuilder
    private func gatewayRow(_ gw: SavedGateway) -> some View {
        let isActive = gw.stableID == self.activeStableID
        let isConnected = gw.stableID == self.appModel.connectedGatewayID
            && self.appModel.gatewayServerName != nil

        HStack {
            VStack(alignment: .leading, spacing: 2) {
                HStack(spacing: 6) {
                    if isConnected {
                        Circle()
                            .fill(Color.green)
                            .frame(width: 8, height: 8)
                    } else if isActive {
                        Circle()
                            .fill(Color.orange)
                            .frame(width: 8, height: 8)
                    }
                    Text(verbatim: gw.displayName)
                        .fontWeight(isActive ? .semibold : .regular)
                }
                Text(verbatim: "\(gw.host):\(gw.port)")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
            }
            Spacer()

            if self.connectingStableID == gw.stableID {
                ProgressView()
                    .progressViewStyle(.circular)
            } else if !isConnected {
                Button("Switch") {
                    Task { await self.switchTo(gw) }
                }
                .buttonStyle(.bordered)
                .controlSize(.small)
                .disabled(self.connectingStableID != nil)
            } else {
                Text("Connected")
                    .font(.footnote)
                    .foregroundStyle(.green)
            }
        }
        .contextMenu {
            Button {
                self.editingGateway = gw
                self.editName = gw.displayName
            } label: {
                Label("Rename", systemImage: "pencil")
            }
            Button(role: .destructive) {
                GatewayListStore.delete(stableID: gw.stableID)
                if self.activeStableID == gw.stableID {
                    GatewayListStore.saveActiveID(nil)
                }
                self.reload()
            } label: {
                Label("Delete", systemImage: "trash")
            }
        }
    }

    @ViewBuilder
    private func renameSheet(_ gw: SavedGateway) -> some View {
        NavigationStack {
            Form {
                TextField("Display Name", text: self.$editName)
            }
            .navigationTitle("Rename Gateway")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Cancel") { self.editingGateway = nil }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button("Save") {
                        var updated = gw
                        updated.displayName = self.editName.trimmingCharacters(in: .whitespacesAndNewlines)
                        if !updated.displayName.isEmpty {
                            GatewayListStore.upsert(updated)
                            self.reload()
                        }
                        self.editingGateway = nil
                    }
                }
            }
        }
        .presentationDetents([.medium])
    }

    private func switchTo(_ gw: SavedGateway) async {
        self.connectingStableID = gw.stableID
        defer { self.connectingStableID = nil }

        // Disconnect current if connected.
        self.appModel.disconnectGateway()

        // Set this as the active gateway.
        GatewayListStore.saveActiveID(gw.stableID)
        self.activeStableID = gw.stableID

        // Update the preferred stableID so existing flow picks it up.
        GatewaySettingsStore.savePreferredGatewayStableID(gw.stableID)
        UserDefaults.standard.set(gw.stableID, forKey: "gateway.preferredStableID")

        // Save last connection info for reconnect.
        GatewaySettingsStore.saveLastGatewayConnectionManual(
            host: gw.host, port: gw.port, useTLS: gw.useTLS, stableID: gw.stableID)

        // Update manual gateway fields.
        UserDefaults.standard.set(true, forKey: "gateway.manual.enabled")
        UserDefaults.standard.set(gw.host, forKey: "gateway.manual.host")
        UserDefaults.standard.set(gw.port, forKey: "gateway.manual.port")
        UserDefaults.standard.set(gw.useTLS, forKey: "gateway.manual.tls")

        // Connect.
        await self.gatewayController.connectManual(host: gw.host, port: gw.port, useTLS: gw.useTLS)
    }

    private func deleteGateways(at offsets: IndexSet) {
        for idx in offsets {
            let gw = self.savedGateways[idx]
            GatewayListStore.delete(stableID: gw.stableID)
            if self.activeStableID == gw.stableID {
                GatewayListStore.saveActiveID(nil)
            }
        }
        self.reload()
    }

    private func reload() {
        self.savedGateways = GatewayListStore.loadAll()
        self.activeStableID = GatewayListStore.loadActiveID()
    }
}
