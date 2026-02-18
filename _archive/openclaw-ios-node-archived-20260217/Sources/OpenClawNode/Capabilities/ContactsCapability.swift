#if os(iOS)
import Contacts

/// Contacts capability — search and read contacts.
public final class ContactsCapability: CapabilityHandler {
    public let name = "contacts"
    public let actions = ["search", "list"]
    
    private let store = CNContactStore()
    
    public init() {}
    
    public func execute(action: String, params: [String: Any],
                       completion: @escaping (Result<[String: Any], Error>) -> Void) {
        switch action {
        case "search":
            guard let query = params["query"] as? String else {
                completion(.failure(CapabilityError.invalidParams("Missing 'query'")))
                return
            }
            searchContacts(query: query, completion: completion)
            
        case "list":
            let limit = params["limit"] as? Int ?? 20
            listContacts(limit: limit, completion: completion)
            
        default:
            completion(.failure(CapabilityError.unknownAction(action)))
        }
    }
    
    private func searchContacts(query: String, completion: @escaping (Result<[String: Any], Error>) -> Void) {
        requestAccess { [weak self] granted in
            guard granted else {
                completion(.failure(CapabilityError.permissionDenied("contacts")))
                return
            }
            
            let keys = [CNContactGivenNameKey, CNContactFamilyNameKey,
                       CNContactPhoneNumbersKey, CNContactEmailAddressesKey] as [CNKeyDescriptor]
            let predicate = CNContact.predicateForContacts(matchingName: query)
            
            do {
                let contacts = try self?.store.unifiedContacts(matching: predicate, keysToFetch: keys) ?? []
                let results = contacts.prefix(10).map { contact -> [String: Any] in
                    return [
                        "name": "\(contact.givenName) \(contact.familyName)".trimmingCharacters(in: .whitespaces),
                        "phones": contact.phoneNumbers.map { $0.value.stringValue },
                        "emails": contact.emailAddresses.map { $0.value as String }
                    ]
                }
                completion(.success(["contacts": Array(results), "count": results.count]))
            } catch {
                completion(.failure(error))
            }
        }
    }
    
    private func listContacts(limit: Int, completion: @escaping (Result<[String: Any], Error>) -> Void) {
        requestAccess { [weak self] granted in
            guard granted else {
                completion(.failure(CapabilityError.permissionDenied("contacts")))
                return
            }
            
            let keys = [CNContactGivenNameKey, CNContactFamilyNameKey] as [CNKeyDescriptor]
            var contacts: [[String: String]] = []
            let request = CNContactFetchRequest(keysToFetch: keys)
            request.sortOrder = .givenName
            
            do {
                try self?.store.enumerateContacts(with: request) { contact, stop in
                    contacts.append(["name": "\(contact.givenName) \(contact.familyName)"])
                    if contacts.count >= limit { stop.pointee = true }
                }
                completion(.success(["contacts": contacts, "count": contacts.count]))
            } catch {
                completion(.failure(error))
            }
        }
    }
    
    private func requestAccess(completion: @escaping (Bool) -> Void) {
        store.requestAccess(for: .contacts) { granted, _ in
            completion(granted)
        }
    }
}
#endif
